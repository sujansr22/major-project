import os
import pandas as pd

INPUT_FILE = "data_cleaning/processed/final_merged/final_merged_timeseries_clean.csv"
OUTPUT_FILE = "data_cleaning/processed/final_merged/final_merged_imputed.csv"

df = pd.read_csv(INPUT_FILE)
print(f"✅ File loaded: {df.shape}")

df["State"] = df["District_Key"].apply(lambda x: "_".join(x.split("_")[:-1]))

soil_cols = [c for c in df.columns if c.startswith("SOIL_")]
print(f"🧪 Soil columns: {soil_cols}")

for col in soil_cols:
    df[col] = df.groupby("State")[col].transform(
        lambda x: x.fillna(x.mean())
    )
    df[col] = df[col].fillna(df[col].mean())

missing_summary = df.isnull().sum()
print("\n🔍 Missing values after imputation:")
print(missing_summary[missing_summary > 0])

os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
df.to_csv(OUTPUT_FILE, index=False)
print(f"\n✅ Imputed file saved to: {OUTPUT_FILE}")
