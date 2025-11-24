import pandas as pd
import os

INPUT_FILE = "data_cleaning/raw/ICRISAT-District Level Data.csv"
OUTPUT_FILE = "data_cleaning/processed/yield_normalized.csv"

def normalize_district_name(state, district):
    return f"{state.strip().lower()}_{district.strip().lower()}".replace(" ", "_")

df = pd.read_csv(INPUT_FILE)

df["District_Key"] = df.apply(
    lambda row: normalize_district_name(row["State Name"], row["Dist Name"]), axis=1
)

os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
df.to_csv(OUTPUT_FILE, index=False)

print(f"✅ Normalized yield data saved to {OUTPUT_FILE}")
