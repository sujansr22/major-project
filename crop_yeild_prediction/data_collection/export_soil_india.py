import ee
import time

# ✅ Initialize Earth Engine
ee.Initialize(project='crop-yeild-prediction-469409')

# ---------------------------------------------
# SETTINGS
# ---------------------------------------------
BATCH_SIZE = 100  # districts per run

# Helper function: average topsoil 0–30 cm
def topsoil_mean(image, prefix, out_name):
    return image.select([
        f"{prefix}_0-5cm_mean",
        f"{prefix}_5-15cm_mean",
        f"{prefix}_15-30cm_mean"
    ]).reduce(ee.Reducer.mean()).rename(out_name)

# Soil properties
soil_carbon = topsoil_mean(ee.Image("projects/soilgrids-isric/ocd_mean"), "ocd", "Soil_OrganicCarbon")
soil_ph     = topsoil_mean(ee.Image("projects/soilgrids-isric/phh2o_mean"), "phh2o", "Soil_pH")
soil_sand   = topsoil_mean(ee.Image("projects/soilgrids-isric/sand_mean"), "sand", "Soil_Sand")
soil_silt   = topsoil_mean(ee.Image("projects/soilgrids-isric/silt_mean"), "silt", "Soil_Silt")
soil_clay   = topsoil_mean(ee.Image("projects/soilgrids-isric/clay_mean"), "clay", "Soil_Clay")

# Combine into one stack
soil_stack = soil_carbon.addBands([soil_ph, soil_sand, soil_silt, soil_clay])

# ---------------------------------------------
# FUNCTIONS
# ---------------------------------------------
def export_district_soil(asset_path, state_name, dist_name):
    """Export soil properties (0–30 cm) for a district"""
    district_fc = ee.FeatureCollection(asset_path)
    region_name = f"{state_name}_{dist_name}"

    # Calculate mean soil values inside district
    mean_vals = soil_stack.reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=district_fc.geometry(),
        scale=250,
        bestEffort=True
    )

    fc_out = ee.FeatureCollection([
        ee.Feature(None, {
            "state": state_name,
            "district": dist_name,
            "Soil_OrganicCarbon": mean_vals.get("Soil_OrganicCarbon"),
            "Soil_pH": mean_vals.get("Soil_pH"),
            "Soil_Sand": mean_vals.get("Soil_Sand"),
            "Soil_Silt": mean_vals.get("Soil_Silt"),
            "Soil_Clay": mean_vals.get("Soil_Clay"),
        })
    ])

    task = ee.batch.Export.table.toDrive(
        collection=fc_out,
        description=f"SOIL_{region_name}",
        folder="Soil_Exports",
        fileFormat="CSV"
    )
    task.start()
    return f"SOIL_{region_name}"

# ---------------------------------------------
# MAIN LOOP (Batch-wise)
# ---------------------------------------------
with open("backend/district_assets.txt", "r") as f:
    districts = [line.strip() for line in f.readlines() if line.strip()]

total = len(districts)
batch_number = 7  # <-- change this each time
start = (batch_number - 1) * BATCH_SIZE
end   = min(start + BATCH_SIZE, total)

print(f"\n🚀 Exporting districts {start} to {end-1} (total {total})...\n")

for asset in districts[start:end]:
    try:
        fc = ee.FeatureCollection(asset)
        d = fc.first()
        state_name = d.get("NAME_1").getInfo().replace(" ", "_")
        dist_name  = d.get("NAME_2").getInfo().replace(" ", "_")
        task_name = export_district_soil(asset, state_name, dist_name)
        print(f"✅ Export started for {state_name}_{dist_name} → Google Drive/Soil_Exports")
        time.sleep(2)
    except Exception as e:
        print(f"❌ Skipped {asset} → {e}")

print("\n🎯 Soil batch complete! Run again with batch_number+1 to continue.\n")
