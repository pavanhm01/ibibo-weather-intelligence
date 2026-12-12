
import os
import pandas as pd
import matplotlib.pyplot as plt

# ==========================================
# TEAM 4 - BIG DATA VISUALIZATION
# ==========================================

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

RESULTS = os.path.join(BASE_DIR, "results")
OUTPUT = os.path.join(BASE_DIR, "visualizations")

os.makedirs(OUTPUT, exist_ok=True)

print("\n========== TEAM 4 VISUALIZATION ==========")

# ==========================================
# 1. TEMPERATURE ANALYSIS
# ==========================================

print("\n1. Creating temperature visualization...")

temperature_file = os.path.join(
    RESULTS,
    "requirement_A",
    "coolest_timeslot_by_city.csv"
)

temp_df = pd.read_csv(temperature_file)

temp_df["Average Temperature"] = pd.to_numeric(
    temp_df["Average Temperature"],
    errors="coerce"
)

temp_df = temp_df.dropna(
    subset=["Average Temperature"]
)

temp_df = temp_df.sort_values(
    "Average Temperature"
).head(15)

plt.figure(figsize=(12, 7))

plt.barh(
    temp_df["City"],
    temp_df["Average Temperature"]
)

plt.xlabel("Average Temperature (°C)")
plt.ylabel("City")
plt.title("Top 15 Cities - Coolest Recommended Timeslot")
plt.grid(axis="x", alpha=0.25)
plt.tight_layout()

plt.savefig(
    os.path.join(OUTPUT, "temperature_analysis.png"),
    dpi=300
)

plt.close()

print("Temperature visualization created.")

# ==========================================
# 2. RAINFALL ANALYSIS
# ==========================================

print("\n2. Creating rainfall visualization...")

dry_file = os.path.join(
    RESULTS,
    "requirement_B",
    "consecutive_dry_months_details.csv"
)

dry_df = pd.read_csv(dry_file)

dry_counts = (
    dry_df.groupby("City")
    .size()
    .sort_values(ascending=False)
)

plt.figure(figsize=(12, 7))

dry_counts.plot(kind="bar")

plt.xlabel("City")
plt.ylabel("Number of Dry-Month Pairs")
plt.title("Cities with Consecutive Two-Month Dry Periods")
plt.xticks(rotation=60, ha="right")
plt.grid(axis="y", alpha=0.25)
plt.tight_layout()

plt.savefig(
    os.path.join(OUTPUT, "rainfall_analysis.png"),
    dpi=300
)

plt.close()

print("Rainfall visualization created.")

# ==========================================
# 3. TRAVEL RECOMMENDATION ANALYSIS
# ==========================================

print("\n3. Creating travel recommendation visualization...")

travel_file = os.path.join(
    RESULTS,
    "industry_analysis",
    "best_travel_month_by_city.csv"
)

travel_df = pd.read_csv(travel_file)

travel_df["Average Temperature (C)"] = pd.to_numeric(
    travel_df["Average Temperature (C)"],
    errors="coerce"
)

travel_df["Average Monthly Rainfall (mm)"] = pd.to_numeric(
    travel_df["Average Monthly Rainfall (mm)"],
    errors="coerce"
)

travel_df = travel_df.dropna(
    subset=[
        "Average Temperature (C)",
        "Average Monthly Rainfall (mm)"
    ]
)

plt.figure(figsize=(12, 7))

plt.scatter(
    travel_df["Average Temperature (C)"],
    travel_df["Average Monthly Rainfall (mm)"],
    alpha=0.7
)

plt.xlabel("Average Temperature (°C)")
plt.ylabel("Average Monthly Rainfall (mm)")
plt.title("Travel Recommendations - Temperature vs Rainfall")
plt.grid(alpha=0.3)
plt.tight_layout()

plt.savefig(
    os.path.join(OUTPUT, "travel_recommendations.png"),
    dpi=300
)

plt.close()

print("Travel recommendation visualization created.")

# ==========================================
# 4. DATA QUALITY ANALYSIS
# ==========================================

print("\n4. Creating data quality visualization...")

fill_file = os.path.join(
    RESULTS,
    "fill_rate",
    "fill_rate_report.csv"
)

fill_df = pd.read_csv(fill_file)

# Actual column names from your fill-rate report
fill_df["Fill_Rate_Percentage"] = pd.to_numeric(
    fill_df["Fill_Rate_Percentage"],
    errors="coerce"
)

fill_df = fill_df.dropna(
    subset=["Fill_Rate_Percentage"]
)

fill_df = fill_df.sort_values(
    "Fill_Rate_Percentage"
)

plt.figure(figsize=(12, 10))

plt.barh(
    fill_df["Column_Name"],
    fill_df["Fill_Rate_Percentage"]
)

plt.xlabel("Fill Rate (%)")
plt.ylabel("Dataset Column")
plt.title("Dataset Column-wise Fill Rate")
plt.xlim(0, 100)
plt.grid(axis="x", alpha=0.25)
plt.tight_layout()

plt.savefig(
    os.path.join(OUTPUT, "data_quality.png"),
    dpi=300
)

plt.close()

print("Data quality visualization created.")

# ==========================================
# 5. FINAL SUMMARY
# ==========================================

print("\n========== VISUALIZATION SUMMARY ==========")

files = [
    "temperature_analysis.png",
    "rainfall_analysis.png",
    "travel_recommendations.png",
    "data_quality.png"
]

success_count = 0

for filename in files:

    filepath = os.path.join(OUTPUT, filename)

    if os.path.exists(filepath):
        print("[SUCCESS]", filename)
        success_count += 1
    else:
        print("[MISSING]", filename)

print("\nCharts generated:", success_count, "/", len(files))

print("\nOutput folder:", OUTPUT)

if success_count == 4:
    print("\nALL VISUALIZATIONS COMPLETED SUCCESSFULLY!")
else:
    print("\nSome visualizations need attention.")
