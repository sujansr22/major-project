import os
import pandas as pd
from glob import glob

base = "data_cleaning/processed/normalized"

folders = {
    "NDVI": os.path.join(base, "NDVI"),
    "Rainfall": os.path.join(base, "Rainfall"),
    "TEMP": os.path.join(base, "TEMP"),
    "SOIL": os.path.join(base, "Soil")
}

output_dir = "data_cleaning/processed/final_merged"
os.makedirs(output_dir, exist_ok=True)

district_keys = set()
for folder in folders.values():
    files = glob(os.path.join(folder, "*.csv"))
    for f in files:
        key = os.path.basename(f).replace(".csv", "")
        district_keys.add(key)

print(f"✅ Found {len(district_keys)} unique districts")

merged_dfs = []

for district in sorted(district_keys):
    district_data = {"District_Key": district}

    for dtype, folder in folders.items():
        fpath = os.path.join(folder, f"{district}.csv")
        if os.path.exists(fpath):
            df = pd.read_csv(fpath)

            if dtype == "SOIL":
                for col in df.columns:
                    if col not in ["state", "district", "system:index", ".geo"]:
                        val = df[col].values[0]
                        district_data[f"SOIL_{col}"] = val

            else:
                if "month" in df.columns:
                    for m in range(1, 13):
                        sub = df[df["month"] == m]
                        if not sub.empty:
                            numeric = sub.select_dtypes(include=["number"]).mean()
                            for col, val in numeric.items():
                                if col != "month":
                                    district_data[f"{dtype}_{col}_M{m}"] = val
                        else:
                            if dtype == "Rainfall":
                                district_data[f"{dtype}_precipitation_M{m}"] = 0
                            else:
                                district_data[f"{dtype}_value_M{m}"] = None
                else:
                    numeric = df.select_dtypes(include=["number"]).mean()
                    for col, val in numeric.items():
                        district_data[f"{dtype}_{col}_mean"] = val

    merged_dfs.append(district_data)

final_df = pd.DataFrame(merged_dfs)

month_cols = [c for c in final_df.columns if "_M" in c]
final_df[month_cols] = final_df[month_cols].fillna(method="ffill", axis=1).fillna(method="bfill", axis=1)

final_path = os.path.join(output_dir, "final_merged_timeseries_clean.csv")
final_df.to_csv(final_path, index=False)

print(f"\n🎯 All districts merged successfully with cleaned monthly time series! Saved to: {final_path}")
