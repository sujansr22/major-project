import ee
import os

# ✅ Initialize Earth Engine
ee.Initialize(project='crop-yeild-prediction-469409')

# ---------------------------------------------
# SETTINGS
# ---------------------------------------------
START_DATE = '2024-01-01'
END_DATE   = '2024-12-31'
BATCH_SIZE = 50   # districts per run

# Sentinel-2 dataset
S2 = ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED") \
        .filterDate(START_DATE, END_DATE) \
        .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 20))

# ---------------------------------------------
# LOAD DISTRICTS LIST
# ---------------------------------------------
with open("backend/district_assets.txt", "r") as f:
    district_assets = [line.strip() for line in f if line.strip()]

total_districts = len(district_assets)

# ---------------------------------------------
# TRACK PROGRESS
# ---------------------------------------------
PROGRESS_FILE = "progress.txt"

if os.path.exists(PROGRESS_FILE):
    with open(PROGRESS_FILE, "r") as f:
        start_index = int(f.read().strip())
else:
    start_index = 0

end_index = min(start_index + BATCH_SIZE, total_districts)
batch = district_assets[start_index:end_index]

if not batch:
    print("🎉 All districts have been exported! Nothing left to run.")
    exit()

# ---------------------------------------------
# FUNCTIONS
# ---------------------------------------------
def calculate_ndvi(image):
    ndvi = image.normalizedDifference(['B8', 'B4']).rename('NDVI')
    return image.addBands(ndvi)

def export_district_ndvi(asset_path, state_name, dist_name):
    district_fc = ee.FeatureCollection(asset_path)
    district = district_fc.first()

    region_name = f"{state_name}_{dist_name}"

    ndvi_col = S2.map(calculate_ndvi).map(lambda img: img.clip(district_fc))

    months = ee.List.sequence(1, 12)
    def monthly_mean(m):
        m = ee.Number(m).int()
        start = ee.Date.fromYMD(2024, m, 1)
        end = start.advance(1, "month")
        ndvi_month = ndvi_col.filterDate(start, end).mean().select("NDVI")
        mean_val = ndvi_month.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=district_fc.geometry(),
            scale=30,
            bestEffort=True
        )
        return ee.Feature(None, {
            "state": state_name,
            "district": dist_name,
            "month": m,
            "NDVI": mean_val.get("NDVI")
        })
    monthly_features = months.map(monthly_mean)
    fc_out = ee.FeatureCollection(monthly_features)

    task = ee.batch.Export.table.toDrive(
        collection=fc_out,
        description=f"NDVI_{region_name}_2024",
        folder="NDVI_Exports",   # 📂 Custom folder in Google Drive
        fileFormat="CSV"
    )
    task.start()
    print(f"✅ Export started for {region_name} → Google Drive/NDVI_Exports")
    return f"NDVI_{region_name}_2024"

def check_task_status():
    """Check current Earth Engine tasks and summarize statuses."""
    tasks = ee.batch.Task.list()
    status_count = {"RUNNING":0, "READY":0, "COMPLETED":0, "FAILED":0, "CANCELLED":0}
    for t in tasks:
        s = t.status().get("state", "UNKNOWN")
        if s in status_count:
            status_count[s] += 1
    print("\n📊 Current Earth Engine Task Status:")
    for k,v in status_count.items():
        print(f"   {k}: {v}")

# ---------------------------------------------
# MAIN LOOP
# ---------------------------------------------
print(f"\n🚀 Exporting districts {start_index} to {end_index-1} "
      f"(total {total_districts})...\n")

submitted_tasks = []   # collect task names for this batch

for asset in batch:
    district_fc = ee.FeatureCollection(asset)
    district = district_fc.first()
    state_name = district.get("NAME_1").getInfo().replace(" ", "_")
    dist_name = district.get("NAME_2").getInfo().replace(" ", "_")

    task_name = export_district_ndvi(asset, state_name, dist_name)
    submitted_tasks.append(task_name)

# Update progress
with open(PROGRESS_FILE, "w") as f:
    f.write(str(end_index))

print(f"\n✅ Batch {start_index}–{end_index-1} submitted.")
print(f"▶ Next run will continue from district {end_index}.\n")

# Show which tasks were started
print("📋 Tasks submitted in this batch:")
for name in submitted_tasks:
    print("   •", name)

# Show task queue status
check_task_status()
