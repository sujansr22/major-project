
const backend = '';

const districtSelect = document.getElementById('districtSelect');
const startDateInput = document.getElementById('startDate');
const endDateInput = document.getElementById('endDate');
const fetchBtn = document.getElementById('fetchBtn');
const downloadCsv = document.getElementById('downloadCsv');
const logEl = document.getElementById('log');

const cropSelect = document.getElementById('cropSelect');
const seasonSelect = document.getElementById('seasonSelect');
const areaInput = document.getElementById('areaInput');
const predictBtn = document.getElementById('predictBtn');
const reportBox = document.getElementById('reportBox');
const downloadReport = document.getElementById('downloadReport');

const canvas = document.getElementById('combinedChart');
let combinedChart = null;
let lastTimeseries = [];
let lastPredictionPerHa = null;

const METRIC_A = 'NDVI_mean';
const METRIC_B = 'TEMP_mean';

function log(...args) {
  const ts = new Date().toLocaleTimeString();
  if (logEl) logEl.textContent += `[${ts}] ${args.join(' ')}\n`;
}

async function loadDistricts() {
  try {
    const res = await fetch(`${backend}/api/districts`);
    const list = await res.json();
    districtSelect.innerHTML = '<option value="">-- Select district --</option>';
    list.forEach(d => {
      const opt = document.createElement('option');
      opt.value = d.id || d;
      opt.textContent = d.name || d;
      districtSelect.appendChild(opt);
    });
    log(`Loaded ${list.length} districts`);
  } catch (e) {
    log('Could not load districts');
  }
}

async function loadCrops() {
  try {
    const res = await fetch(`${backend}/api/crops`);
    const list = await res.json();
    cropSelect.innerHTML = '<option value="">-- Select crop --</option>';
    list.forEach(c => {
      const opt = document.createElement('option');
      opt.value = c;
      opt.textContent = c;
      cropSelect.appendChild(opt);
    });
  } catch {
    log('Could not load crops');
  }
}

async function fetchNdvi() {
  try {
    fetchBtn.disabled = true;
    const payload = {
      district: districtSelect.value || null,
      start: startDateInput.value || null,
      end: endDateInput.value || null
    };
    const res = await fetch(`${backend}/api/ndvi`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || 'NDVI fetch failed');

    lastTimeseries = data.timeseries || [];
    if (lastTimeseries.length === 0) {
      log('No NDVI rows returned for this district.');
      fetchBtn.disabled = false;
      return;
    }

    prepareCsvDownload(data.csv_base64);

    drawCombinedChart(METRIC_A, METRIC_B, lastPredictionPerHa);
    log(`Fetched NDVI for ${districtSelect.value} — ${lastTimeseries.length} records`);
  } catch (err) {
    log('Error fetching NDVI: ' + (err.message || err));
  } finally {
    fetchBtn.disabled = false;
  }
}

function prepareCsvDownload(b64) {
  if (!b64) { downloadCsv.style.display = 'none'; return; }
  const bytes = atob(b64);
  const arr = new Uint8Array(bytes.length);
  for (let i = 0; i < bytes.length; i++) arr[i] = bytes.charCodeAt(i);
  const blob = new Blob([arr], { type: 'text/csv' });
  downloadCsv.href = URL.createObjectURL(blob);
  downloadCsv.download = 'ndvi_timeseries.csv';
  downloadCsv.style.display = 'inline-block';
}

function drawCombinedChart(metricA, metricB, predictedPerHa) {
  if (!lastTimeseries || lastTimeseries.length === 0) {
    log('No NDVI data to draw.');
    return;
  }

  let rawX = lastTimeseries.map((r, i) => {
    const v = r[metricB];
    return (v === undefined || v === null || v === '') ? null : v;
  });

  const haveValidX = rawX.some(x => x !== null);
  let labels;
  if (!haveValidX) {
    labels = lastTimeseries.map((_, i) => `Rec ${i + 1}`);
  } else {
    labels = rawX.map((x, i) => (x === null ? `Rec ${i + 1}` : (typeof x === 'number' ? x.toFixed(2) : String(x))));
    if (new Set(labels).size <= 1) {
      labels = lastTimeseries.map((_, i) => `Rec ${i + 1}`);
    }
  }

  const ndviVals = lastTimeseries.map(r => {
    const v = r[metricA];
    return (v === undefined || v === null) ? null : +v;
  });

  let yieldSeries = [];
  if (predictedPerHa != null && !isNaN(predictedPerHa)) {
    yieldSeries = lastTimeseries.map(() => +predictedPerHa);
  } else {
    yieldSeries = lastTimeseries.map(() => null);
  }

  let dup = false;
  if (labels.length === 1) {
    labels = [labels[0], labels[0] + ' (dup)'];
    ndviVals.push(ndviVals[0]);
    yieldSeries.push(yieldSeries[0]);
    dup = true;
  }

  const datasets = [
    {
      type: 'bar',
      label: metricA,
      data: ndviVals,
      backgroundColor: 'rgba(11,99,214,0.7)',
      borderColor: 'rgba(11,99,214,1)',
      borderWidth: 1,
      yAxisID: 'y',
      barThickness: 24
    },
    {
      type: 'line',
      label: 'Predicted yield (Kg/ha)',
      data: yieldSeries,
      borderColor: 'rgba(22,163,74,1)',
      backgroundColor: 'rgba(22,163,74,0.08)',
      borderWidth: 2,
      tension: 0.25,
      yAxisID: 'y1',
      pointRadius: 4,
      spanGaps: true
    }
  ];

  if (combinedChart) combinedChart.destroy();

  const ctx = canvas.getContext('2d');
  combinedChart = new Chart(ctx, {
    data: { labels, datasets },
    options: {
      responsive: true,
      plugins: {
        legend: { position: 'top' },
        title: { display: true, text: `${metricA} (bars) vs ${metricB} (x), with Predicted Yield` },
        tooltip: {
          mode: 'index',
          intersect: false,
          callbacks: {
            label: function(context) {
              const label = context.dataset.label || '';
              const val = context.raw;
              if (val === null || val === undefined) return label + ': N/A';
              if (context.dataset.yAxisID === 'y1') return `${label}: ${Number(val).toFixed(2)} Kg/ha`;
              return `${label}: ${Number(val).toFixed(3)}`;
            }
          }
        }
      },
      interaction: { mode: 'index', intersect: false },
      scales: {
        x: { title: { display: true, text: metricB + ' (x-axis values)' }, ticks: { maxRotation: 45, minRotation: 0 } },
        y: { type: 'linear', position: 'left', title: { display: true, text: metricA } },
        y1: { type: 'linear', position: 'right', title: { display: true, text: 'Yield (Kg/ha)' }, grid: { drawOnChartArea: false } }
      }
    }
  });

  if (dup) {
    log('Single data row received — duplicated point so chart draws correctly.');
  }
}

async function callPredict() {
  try {
    predictBtn.disabled = true;
    reportBox.textContent = 'Running prediction...';

    const payload = {
      crop: cropSelect.value,
      season: seasonSelect.value,
      area_ha: parseFloat(areaInput.value || 0)
    };

    const res = await fetch(`${backend}/api/predict`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });

    const data = await res.json();
    if (!res.ok) throw new Error(data.error || 'predict failed');

    lastPredictionPerHa = data.per_ha != null ? +data.per_ha : null;
    reportBox.textContent = data.report || 'No report';
    const blob = new Blob([data.report || ''], { type: 'text/plain' });
    downloadReport.href = URL.createObjectURL(blob);
    downloadReport.download = `${payload.crop || 'prediction'}_report.txt`;
    downloadReport.style.display = 'inline-block';

    drawCombinedChart(METRIC_A, METRIC_B, lastPredictionPerHa);
    log(`Prediction done: ${lastPredictionPerHa} Kg/ha`);
  } catch (err) {
    reportBox.textContent = 'Error: ' + (err.message || err);
    log('Prediction error: ' + (err.message || err));
  } finally {
    predictBtn.disabled = false;
  }
}

document.addEventListener('DOMContentLoaded', async () => {
  await loadDistricts();
  await loadCrops();

  ['Kharif', 'Rabi', 'Summer', 'WholeYear'].forEach(s => {
    const o = document.createElement('option'); o.value = s; o.textContent = s; seasonSelect.appendChild(o);
  });

  fetchBtn.addEventListener('click', fetchNdvi);
  predictBtn.addEventListener('click', callPredict);
});
