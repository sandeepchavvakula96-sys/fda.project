
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

sns.set_theme(style="whitegrid")

def create_charts(csv_path, output_dir):
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(csv_path)

    plt.figure(figsize=(9,5))
    df["disease"].value_counts().sort_values().plot(kind="barh")
    plt.title("Patient Records by Disease")
    plt.xlabel("Number of Patients"); plt.ylabel("Disease")
    plt.tight_layout(); plt.savefig(out/"disease_distribution.png", dpi=150); plt.close()

    plt.figure(figsize=(8,5))
    monthly = df.assign(month=pd.to_datetime(df.admission_date).dt.to_period("M").astype(str)).groupby("month").size()
    monthly.plot(marker="o")
    plt.title("Monthly Hospital Admissions")
    plt.xlabel("Month"); plt.ylabel("Admissions")
    plt.xticks(rotation=45); plt.tight_layout()
    plt.savefig(out/"monthly_admissions.png", dpi=150); plt.close()

    plt.figure(figsize=(8,5))
    df["department"].value_counts().plot(kind="bar")
    plt.title("Admissions by Department")
    plt.xlabel("Department"); plt.ylabel("Patient Records")
    plt.xticks(rotation=25, ha="right"); plt.tight_layout()
    plt.savefig(out/"department_admissions.png", dpi=150); plt.close()

    plt.figure(figsize=(7,5))
    df["gender"].value_counts().plot(kind="pie", autopct="%1.1f%%", startangle=90)
    plt.title("Patient Gender Distribution"); plt.ylabel("")
    plt.tight_layout(); plt.savefig(out/"gender_distribution.png", dpi=150); plt.close()

    plt.figure(figsize=(8,5))
    df["age"].plot(kind="hist", bins=15, density=True)
    plt.title("Patient Age Distribution")
    plt.xlabel("Age"); plt.ylabel("Frequency")
    plt.tight_layout(); plt.savefig(out/"age_distribution.png", dpi=150); plt.close()
