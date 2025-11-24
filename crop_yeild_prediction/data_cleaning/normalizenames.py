import os
import pandas as pd

folders = {
    "NDVI": r"data_cleaning/raw/NDVI_Exports",
    "Rainfall": r"data_cleaning/raw/Rainfall_Exports",
    "TEMP": r"data_cleaning/raw/Temperature_Exports",
    "SOIL": r"data_cleaning/raw/Soil_Exports"
}

output_base = r"data_cleaning/processed/normalized"

for key in folders.keys():
    os.makedirs(os.path.join(output_base, key), exist_ok=True)


def normalize_filename(filename: str) -> str:
    """Convert raw filename into normalized district key"""
    name = os.path.basename(filename).replace(".csv", "")

    for prefix in ["NDVI_", "Rainfall_", "SOIL_", "TEMP_", "Temperature_"]:
        if name.startswith(prefix):
            name = name[len(prefix):]

    parts = name.split("_")
    if parts[-1].isdigit() and len(parts[-1]) == 4:
        parts = parts[:-1]
    name = "_".join(parts)

    return name

def process_files():
    for dataset, folder in folders.items():
        print(f"📂 Processing {dataset} from {folder}...")

        for file in os.listdir(folder):
            if not file.endswith(".csv"):
                continue

            filepath = os.path.join(folder, file)
            df = pd.read_csv(filepath)

            norm_name = normalize_filename(file)

            out_path = os.path.join(output_base, dataset, f"{norm_name}.csv")
            df.to_csv(out_path, index=False)

            print(f"✅ {file} → {out_path}")

    print("\n🎯 All files normalized and saved in:", output_base)


if __name__ == "__main__":
    process_files()
