# Shipping Intelligence Mini Project
# Models a shipping invoice reconciliation workflow.
# Compares quoted vs billed costs across carriers and summarizes performance.

import pandas as pd

print("=" * 55)
print("  Shipping Intelligence — Invoice Reconciliation")
print("=" * 55)

# --- Load data ---
try:
    df = pd.read_csv("shipping_data.csv")
except FileNotFoundError:
    print("Error: shipping_data.csv not found. Make sure it's in the same folder.")
    exit()

print(f"\nLoaded {len(df)} shipments, {df.shape[1]} columns")
print("\nFirst 5 rows:")
print(df.head())

# Check for missing values
missing = df.isnull().sum()
if missing.any():
    print("\nHeads up — missing values detected:")
    print(missing[missing > 0])

# --- Invoice variance ---
# How much more (or less) was billed vs quoted?
df["invoice_variance"] = df["billed_cost"] - df["quoted_cost"]
df["variance_pct"] = (df["invoice_variance"] / df["quoted_cost"] * 100).round(2)

print("\nVariance sample (first 8 rows):")
print(df[["tracking_number", "carrier", "quoted_cost",
          "billed_cost", "invoice_variance", "variance_pct"]].head(8).to_string(index=False))

# --- Flag shipments with significant variance ---
# Absolute value catches both over- and under-billing
VARIANCE_THRESHOLD = 1.00
df["significant_variance"] = df["invoice_variance"].abs() > VARIANCE_THRESHOLD

flagged = df[df["significant_variance"]].copy()
print(f"\nShipments with variance > ${VARIANCE_THRESHOLD:.2f}: {len(flagged)} of {len(df)}")

if not flagged.empty:
    print(flagged[["tracking_number", "carrier", "quoted_cost",
                    "billed_cost", "invoice_variance", "variance_pct"]].to_string(index=False))

# --- Convert Yes/No columns to numeric for aggregation ---
for col, new_col in [("on_time", "on_time_flag"), ("damage", "damage_flag")]:
    if col in df.columns:
        df[new_col] = df[col].str.strip().str.lower().map({"yes": 1, "no": 0})
        if df[new_col].isnull().any():
            print(f"Warning: some values in '{col}' couldn't be mapped and were set to NaN.")

# --- Summary by carrier ---
agg_cols = {
    "tracking_number":   ("tracking_number",   "count"),
    "total_spend":       ("billed_cost",        "sum"),
    "avg_quoted":        ("quoted_cost",        "mean"),
    "avg_billed":        ("billed_cost",        "mean"),
    "avg_variance":      ("invoice_variance",   "mean"),
}

# Only include on_time / damage if the flag columns exist
if "on_time_flag" in df.columns:
    agg_cols["on_time_pct"] = ("on_time_flag", "mean")
if "damage_flag" in df.columns:
    agg_cols["damage_rate"] = ("damage_flag", "mean")

summary = df.groupby("carrier").agg(**agg_cols).round(2)

# Convert proportions to percentages
for col in ["on_time_pct", "damage_rate"]:
    if col in summary.columns:
        summary[col] = (summary[col] * 100).round(1)

# Sort by lowest average billed cost
summary = summary.sort_values("avg_billed", ascending=True)

print("\nCarrier Summary:")
print(summary.to_string())

# --- Save summary ---
summary.to_csv("summary_by_carrier.csv", index=True)
print("\nSaved: summary_by_carrier.csv")

# --- Business conclusions ---
print("\n" + "=" * 55)
print("  Summary")
print("=" * 55)

cheapest   = summary["avg_billed"].idxmin()
priciest   = summary["avg_billed"].idxmax()

print(f"\nCheapest carrier (avg billed): {cheapest}  ${summary.loc[cheapest, 'avg_billed']:.2f}")
print(f"Most expensive:                {priciest}  ${summary.loc[priciest, 'avg_billed']:.2f}")

if "on_time_pct" in summary.columns:
    best_ot = summary["on_time_pct"].idxmax()
    print(f"Best on-time rate:             {best_ot}  {summary.loc[best_ot, 'on_time_pct']}%")

if "damage_rate" in summary.columns:
    least_damage = summary["damage_rate"].idxmin()
    print(f"Lowest damage rate:            {least_damage}  {summary.loc[least_damage, 'damage_rate']}%")

if "avg_variance" in summary.columns:
    least_variance = summary["avg_variance"].idxmin()
    print(f"Smallest avg overbilling:      {least_variance}  +${summary.loc[least_variance, 'avg_variance']:.2f}")

print(f"\n{len(flagged)} of {len(df)} shipments flagged for billing review (variance > ${VARIANCE_THRESHOLD:.2f})")
print("\nAnalysis complete.")
