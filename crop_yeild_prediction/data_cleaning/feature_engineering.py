import pandas as pd
import os

INPUT_FILE = "data_cleaning/processed/final_merged/final_merged_imputed.csv"
OUTPUT_FILE = "data_cleaning/processed/final_merged/final_features.csv"

df = pd.read_csv(INPUT_FILE)
print(f"✅ Loaded: {df.shape}")

feature_rows = []

for _, row in df.iterrows():
    district = row["District_Key"]
    features = {"District_Key": district}

    for dtype in ["NDVI", "Rainfall", "SOIL", "TEMP"]:
        cols = [c for c in df.columns if c.startswith(dtype)]

        if not cols:
            continue

        if dtype == "SOIL":
            for c in cols:
                features[c] = row[c]

        else:
            series = row[cols].values

            features[f"{dtype}_mean"] = pd.to_numeric(series, errors="coerce").mean()
            features[f"{dtype}_std"] = pd.to_numeric(series, errors="coerce").std()
            features[f"{dtype}_min"] = pd.to_numeric(series, errors="coerce").min()
            features[f"{dtype}_max"] = pd.to_numeric(series, errors="coerce").max()

    feature_rows.append(features)

final_df = pd.DataFrame(feature_rows)
os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
final_df.to_csv(OUTPUT_FILE, index=False)

print(f"🎯 Feature dataset created: {OUTPUT_FILE} with shape {final_df.shape}")
