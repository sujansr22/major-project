import ee
import time

# ✅ Initialize Earth Engine with your project
ee.Initialize(project='crop-yeild-prediction-469409')

# ---------------------------------------------
# SETTINGS
# ---------------------------------------------
START_YEAR = 2024
END_YEAR   = 2024
BATCH_SIZE = 100  # 🔥 Now each batch handles 100 districts

# Temperature dataset (TerraClimate, monthly resolution, 4km)
dataset = ee.ImageCollection("IDAHO_EPSCOR/TERRACLIMATE") \
    .filter(ee.Filter.calendarRange(START_YEAR, END_YEAR, "year"))

# ---------------------------------------------
# FUNCTIONS
# ---------------------------------------------
def export_district_temperature(asset_path, state_name, dist_name):
    """Export monthly average temperature for a district"""
    district_fc = ee.FeatureCollection(asset_path)
    region_name = f"{state_name}_{dist_name}"

    # Monthly loop
    months = ee.List.sequence(1, 12)
    def monthly_temp(m):
        m = ee.Number(m).int()
        start = ee.Date.fromYMD(START_YEAR, m, 1)
        end   = start.advance(1, "month")
        temp_month = dataset.filterDate(start, end).select("tmmx").mean()  # Tmax
        mean_val = temp_month.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=district_fc.geometry(),
            scale=4000,
            bestEffort=True
        )
        return ee.Feature(None, {
            "state": state_name,
            "district": dist_name,
            "month": m,
            "temperature_C": ee.Number(mean_val.get("tmmx")).divide(10)  # TerraClimate stores ×10
        })

    monthly_features = months.map(monthly_temp)
    fc_out = ee.FeatureCollection(monthly_features)

    task = ee.batch.Export.table.toDrive(
        collection=fc_out,
        description=f"TEMP_{region_name}_{START_YEAR}",
        folder="Temperature_Exports",
        fileFormat="CSV"
    )
    task.start()
    return f"TEMP_{region_name}_{START_YEAR}"


# ---------------------------------------------
# MAIN LOOP (Batch-wise)
# ---------------------------------------------
with open("backend/district_assets.txt", "r") as f:
    districts = [line.strip() for line in f.readlines() if line.strip()]

total = len(districts)
batch_number = int(input("Enter batch number (e.g. 1, 2, 3...): "))

# ✅ Fixed batch calculation
start = (batch_number - 1) * BATCH_SIZE
end   = min(start + BATCH_SIZE, total)

print(f"\n🚀 Exporting districts {start} to {end-1} (total {total})...\n")

for asset in districts[start:end]:
    try:
        fc = ee.FeatureCollection(asset)
        d = fc.first()
        state_name = d.get("NAME_1").getInfo().replace(" ", "_")
        dist_name  = d.get("NAME_2").getInfo().replace(" ", "_")
        task_name = export_district_temperature(asset, state_name, dist_name)
        print(f"✅ Export started for {state_name}_{dist_name} → Google Drive/Temperature_Exports")
        time.sleep(2)  # avoid hitting task limits too fast
    except Exception as e:
        print(f"❌ Skipped {asset} → {e}")

print(f"\n🎯 Batch {batch_number} complete ({start}–{end-1}). Run again with batch_number+1 to continue.\n")
