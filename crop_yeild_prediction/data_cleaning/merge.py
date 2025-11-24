import pandas as pd

df_all = pd.read_csv(r"D:\MP-dev\crop_yeild_prediction\data_cleaning\processed\predicted_yield.csv")
df_partial = pd.read_csv(r"D:\MP-dev\crop_yeild_prediction\data_cleaning\processed\final_dataset.csv")

df_all.columns = df_all.columns.str.strip()
df_partial.columns = df_partial.columns.str.strip()

df_merged = pd.merge(df_all, df_partial, on="District_Key", how="outer")

for col in df_merged.select_dtypes(include="number").columns:
    df_merged[col] = df_merged[col].fillna(0)

for col in df_merged.select_dtypes(include="object").columns:
    df_merged[col] = df_merged[col].fillna("")
df_merged.to_csv('merged.csv', index=False) 