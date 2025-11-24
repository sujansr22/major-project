
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import os

file_path = r"data_cleaning\processed\final_merged\final_merged_imputed.csv"
plots_dir = r"data_cleaning\processed\plots"
os.makedirs(plots_dir, exist_ok=True)

df = pd.read_csv(file_path)
print(f"✅ File loaded: {df.shape}")

print("\n🔍 Missing values summary:")
print(df.isnull().sum())

sample_districts = df["District_Key"].dropna().unique()[:2]

for district in sample_districts:
    ddf = df[df["District_Key"] == district]

    rain_cols = [c for c in ddf.columns if "Rainfall_rainfall_mm" in c]
    if rain_cols:
        plt.figure(figsize=(10, 5))
        plt.plot(range(1, len(rain_cols) + 1), ddf[rain_cols].iloc[0], marker="o")
        plt.title(f"Rainfall Trend - {district}")
        plt.xlabel("Month")
        plt.ylabel("Rainfall (mm)")
        plt.grid(True)
        plt.savefig(os.path.join(plots_dir, f"{district}_rainfall.png"))
        plt.close()

    ndvi_cols = [c for c in ddf.columns if "NDVI_NDVI" in c]
    if ndvi_cols:
        plt.figure(figsize=(10, 5))
        plt.plot(range(1, len(ndvi_cols) + 1), ddf[ndvi_cols].iloc[0], marker="o", color="green")
        plt.title(f"NDVI Trend - {district}")
        plt.xlabel("Month")
        plt.ylabel("NDVI")
        plt.grid(True)
        plt.savefig(os.path.join(plots_dir, f"{district}_ndvi.png"))
        plt.close()

print(f"\n📊 Plots saved in: {plots_dir}")
