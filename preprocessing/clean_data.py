import pandas as pd

def clean_dataset(input_path, output_path):
    df = pd.read_csv(input_path)
    df = df.drop_duplicates(subset=["patient_id"], keep="first")
    # Normalize text fields
    for col in ["gender", "department", "disease", "admission_type", "appointment_status"]:
        df[col] = df[col].astype("string").str.strip().str.title()
    # Convert data types and replace impossible values
    df["age"] = pd.to_numeric(df["age"], errors="coerce")
    df.loc[~df["age"].between(0, 110), "age"] = pd.NA
    df["billing_amount"] = pd.to_numeric(df["billing_amount"], errors="coerce")
    # IQR-based outlier treatment: cap billing values to valid fences
    q1, q3 = df["billing_amount"].quantile([0.25, 0.75])
    iqr = q3 - q1
    if pd.notna(iqr) and iqr > 0:
        df["billing_amount"] = df["billing_amount"].clip(q1 - 1.5*iqr, q3 + 1.5*iqr)
    # Impute missing numeric and categorical values
    df["age"] = df["age"].fillna(df["age"].median()).round().astype(int)
    df["billing_amount"] = df["billing_amount"].fillna(df["billing_amount"].median()).round(2)
    for col in ["gender", "department", "disease", "admission_type", "appointment_status"]:
        df[col] = df[col].fillna(df[col].mode().iloc[0])
    # Validate date columns
    for col in ["admission_date", "discharge_date"]:
        df[col] = pd.to_datetime(df[col], errors="coerce")
    df = df.dropna(subset=["admission_date", "discharge_date"])
    df["admission_date"] = df["admission_date"].dt.strftime("%Y-%m-%d")
    df["discharge_date"] = df["discharge_date"].dt.strftime("%Y-%m-%d")
    df["length_of_stay"] = (
        pd.to_datetime(df["discharge_date"]) - pd.to_datetime(df["admission_date"])
    ).dt.days.clip(lower=0)
    df["age_group"] = pd.cut(df["age"], bins=[0, 17, 35, 55, 75, 110],
                             labels=["0-17","18-35","36-55","56-75","76+"]).astype(str)
    df.to_csv(output_path, index=False)
    return df

if __name__ == "__main__":
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    clean_dataset(root/"dataset"/"hospital_patients_raw.csv",
                  root/"dataset"/"hospital_patients_cleaned.csv")
    print("Cleaned dataset saved.")
