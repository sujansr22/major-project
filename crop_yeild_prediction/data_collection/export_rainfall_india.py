import ee
import time

# ✅ Initialize Earth Engine
ee.Initialize(project='crop-yeild-prediction-469409')

# ---------------------------------------------
# SETTINGS
# ---------------------------------------------
START_DATE = '2024-01-01'
END_DATE   = '2024-12-31'

# CHIRPS Daily Rainfall Dataset (mm/day)
CHIRPS = ee.ImageCollection("UCSB-CHG/CHIRPS/DAILY") \
            .filterDate(START_DATE, END_DATE)

# Load district asset list
with open("backend\district_assets.txt", "r") as f:
    district_assets = [line.strip() for line in f.readlines() if line.strip()]

# Batch size (same as NDVI script)
BATCH_SIZE = 50
TOTAL = len(district_assets)

# ---------------------------------------------
# FUNCTIONS
# ---------------------------------------------
def export_district_rainfall(asset_path, state_name, dist_name):
    """Export monthly rainfall time series for one district"""
    region_name = f"{state_name}_{dist_name}"

    district_fc = ee.FeatureCollection(asset_path)
    
    # Clip CHIRPS to district
    rainfall_col = CHIRPS.map(lambda img: img.clip(district_fc))

    # List months
    months = ee.List.sequence(1, 12)

    def monthly_sum(m):
        m = ee.Number(m).int()
        start = ee.Date.fromYMD(2024, m, 1)
        end = start.advance(1, "month")
        rain_m = rainfall_col.filterDate(start, end).sum().select("precipitation")
        mean_val = rain_m.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=district_fc.geometry(),
            scale=5000,   # CHIRPS resolution ~5km
            bestEffort=True
        )
        return ee.Feature(None, {
            "state": state_name,
            "district": dist_name,
            "month": m,
            "rainfall_mm": mean_val.get("precipitation")
        })

    monthly_features = months.map(monthly_sum)
    fc_out = ee.FeatureCollection(monthly_features)

    # Export to Google Drive
    task = ee.batch.Export.table.toDrive(
        collection=fc_out,
        description=f"Rainfall_{region_name}_2024",
        folder="Rainfall_Exports",   # ✅ Save in separate folder
        fileFormat="CSV"
    )
    task.start()
    print(f"✅ Export started for {region_name} → Google Drive/Rainfall_Exports")
    return f"Rainfall_{region_name}_2024"


def run_batch(start_idx, end_idx):
    """Run exports for a batch of districts"""
    print(f"\n🚀 Exporting districts {start_idx} to {end_idx-1} (total {TOTAL})...\n")
    for asset in district_assets[start_idx:end_idx]:
        try:
            fc = ee.FeatureCollection(asset)
            district = fc.first()
            state_name = district.get("NAME_1").getInfo().replace(" ", "_")
            dist_name = district.get("NAME_2").getInfo().replace(" ", "_")
            export_district_rainfall(asset, state_name, dist_name)
            time.sleep(1)  # Small delay to avoid quota issues
        except Exception as e:
            print(f"❌ Failed for {asset}: {e}")


# ---------------------------------------------
# MAIN EXECUTION
# ---------------------------------------------
if __name__ == "__main__":
    # Read progress file
    try:
        with open("progress_rainfall.txt", "r") as pf:
            start_idx = int(pf.read().strip())
    except FileNotFoundError:
        start_idx = 0

    end_idx = min(start_idx + BATCH_SIZE, TOTAL)

    run_batch(start_idx, end_idx)

    # Save progress
    with open("progress_rainfall.txt", "w") as pf:
        pf.write(str(end_idx))

    if end_idx >= TOTAL:
        print("\n🎉 All districts rainfall exports completed!")
    else:
        print(f"\n⏭️ Batch complete. Next run will continue from district {end_idx}.")
