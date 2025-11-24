import os
import pandas as pd

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

DEFAULT_DATA_FILE = os.path.join(BASE_DIR, "data_cleaning", "processed", "final_features.csv")

FALLBACK_DATA_FILE = os.path.join("/mnt/data", "final_features.csv")

DISTRICT_COLUMN = "District_Key"

DATA_FILE = os.environ.get("DATA_MANAGER_FILE", DEFAULT_DATA_FILE)

DISTRICTS = []

def load_districts():
    global DISTRICTS
    data_path = DATA_FILE if os.path.exists(DATA_FILE) else (FALLBACK_DATA_FILE if os.path.exists(FALLBACK_DATA_FILE) else None)
    if data_path is None:
        print(f"[data_manager] WARNING: No features file found at {DATA_FILE} or {FALLBACK_DATA_FILE}. Returning fallback list.")
        DISTRICTS = ["Kurnool", "Hyderabad", "Bengaluru"]
        return DISTRICTS

    try:
        df = pd.read_csv(data_path)
        print(f"[data_manager] Loaded features file: {data_path} (shape={df.shape})")
        if DISTRICT_COLUMN in df.columns:
            DISTRICTS = sorted(df[DISTRICT_COLUMN].astype(str).unique().tolist())
            print(f"[data_manager] Found {len(DISTRICTS)} unique districts.")
            return DISTRICTS
        else:
            print(f"[data_manager] WARNING: '{DISTRICT_COLUMN}' not found in file columns: {list(df.columns)[:20]}")
            first_col = df.columns[0]
            DISTRICTS = sorted(df[first_col].astype(str).unique().tolist())
            print(f"[data_manager] Using unique values from first column '{first_col}' (count={len(DISTRICTS)})")
            return DISTRICTS
    except Exception as e:
        print(f"[data_manager] ERROR loading districts from {data_path}: {e}")
        DISTRICTS = ["Kurnool", "Hyderabad", "Bengaluru"]
        return DISTRICTS

DISTRICTS = load_districts()
