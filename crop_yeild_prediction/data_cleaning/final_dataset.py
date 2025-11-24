import pandas as pd
import os

YIELD_FILE = "data_cleaning/processed/final_merged/yield_normalized.csv"
FEATURE_FILE = "data_cleaning/processed/final_merged/final_features.csv"
OUTPUT_FILE = "data_cleaning/processed/final_dataset.csv"

df_yield = pd.read_csv(YIELD_FILE)
df_feat = pd.read_csv(FEATURE_FILE)

print("✅ Loaded datasets")
print("Yield shape:", df_yield.shape)
print("Features shape:", df_feat.shape)

for df in [df_yield, df_feat]:
    if "District_Key" in df.columns:
        df["District_Key"] = df["District_Key"].astype(str).str.strip().str.lower()

yield_cols = [col for col in df_yield.columns if "yield" in col.lower() or col == "District_Key"]
df_yield = df_yield[yield_cols]

df_yield_agg = df_yield.groupby("District_Key").mean().reset_index()
print("📊 Aggregated yield shape:", df_yield_agg.shape)

yield_keys = set(df_yield_agg["District_Key"])
feat_keys = set(df_feat["District_Key"])
print(f"🔑 Yield districts: {len(yield_keys)}")
print(f"🔑 Feature districts: {len(feat_keys)}")
print(f"✅ Common districts: {len(yield_keys.intersection(feat_keys))}")

df_final = pd.merge(df_yield_agg, df_feat, on="District_Key", how="inner")
print("🔗 Final dataset shape:", df_final.shape)

os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
df_final.to_csv(OUTPUT_FILE, index=False)

print(f"✅ Final dataset saved to {OUTPUT_FILE}")
