# =============================================================================
# SHIPPING INTELLIGENCE MINI PROJECT
# =============================================================================
# WHAT THIS SCRIPT DOES:
#   Companies like SwifTrade get a QUOTED price from UPS or FedEx before
#   shipping a package. When the actual invoice arrives, the BILLED price
#   is often different (usually higher). This script:
#     1. Reads a CSV of shipment records
#     2. Calculates the difference between quoted and billed cost
#     3. Flags shipments with large overcharges
#     4. Summarizes performance by carrier
#     5. Saves a report and prints business conclusions
#
# WHY THIS MATTERS FOR SWIFTRADE:
#   SwifTrade reconciles quoted vs billed shipping costs at scale.
#   This mini project models that exact workflow in Python + pandas.
# =============================================================================

import pandas as pd   # pandas lets us work with tabular data (like Excel, but in Python)

# =============================================================================
# STEP 1 — LOAD THE DATA
# =============================================================================
# pd.read_csv() reads a CSV file and turns it into a DataFrame.
# A DataFrame is like a spreadsheet table in Python — rows and columns.

print("=" * 60)
print("  SHIPPING INTELLIGENCE MINI PROJECT")
print("=" * 60)

df = pd.read_csv("shipping_data.csv")

# Always look at the first few rows after loading to confirm the data
# looks correct before doing any analysis.
print("\n--- STEP 1: First 5 rows of raw data ---")
print(df.head())

# Quick summary: how many rows and columns do we have?
print(f"\nDataset shape: {df.shape[0]} shipments, {df.shape[1]} columns")

# Check for missing values — real shipping data is often messy.
# isnull().sum() counts missing values per column.
print("\nMissing values per column:")
print(df.isnull().sum())


# =============================================================================
# STEP 2 — CALCULATE INVOICE VARIANCE
# =============================================================================
# WHAT IS INVOICE VARIANCE?
#   When UPS or FedEx quotes $12.50 but bills $13.75, the variance is $1.25.
#   A positive variance means we were overcharged.
#   A negative variance means we were undercharged (rare).
#
# WHY IT MATTERS:
#   At scale, even small variances across thousands of shipments add up
#   to significant money. SwifTrade tracks this to dispute overbilling
#   and improve future cost predictions.

print("\n--- STEP 2: Calculating invoice variance ---")

# invoice_variance: how much MORE (or less) was billed vs quoted
# This runs the subtraction on EVERY row at once — no loop needed!
df["invoice_variance"] = df["billed_cost"] - df["quoted_cost"]

# variance_pct: the variance as a percentage of the quoted cost
# Example: variance $1.25 / quoted $12.50 * 100 = 10.0%
df["variance_pct"] = (df["invoice_variance"] / df["quoted_cost"] * 100).round(2)

# Preview these new columns
print(df[["tracking_number", "carrier", "quoted_cost",
          "billed_cost", "invoice_variance", "variance_pct"]].head(8))


# =============================================================================
# STEP 3 — FLAG LARGE VARIANCES
# =============================================================================
# WHAT IS A FLAG?
#   A flag is a True/False column that marks rows of interest.
#   Here, we flag any shipment where the absolute variance exceeds $1.00.
#   The finance team reviews these flagged shipments to dispute the charge.
#
# WHY $1.00?
#   In production, SwifTrade might use a smarter threshold (e.g., z-scores).
#   For this project, $1.00 is a simple, clear business rule.

print("\n--- STEP 3: Flagging significant variances (> $1.00) ---")

# abs() gives us the absolute value so we catch both over- and under-billing.
df["significant_variance"] = df["invoice_variance"].abs() > 1.00

flagged_count = df["significant_variance"].sum()  # True counts as 1
total_count   = len(df)
print(f"Flagged shipments: {flagged_count} out of {total_count}")

# Show only the flagged shipments
flagged = df[df["significant_variance"] == True].copy()
print(f"\nFlagged shipments detail:")
print(flagged[["tracking_number", "carrier", "quoted_cost",
               "billed_cost", "invoice_variance", "variance_pct"]].to_string(index=False))


# =============================================================================
# STEP 4 — CONVERT on_time TO A NUMERIC FLAG
# =============================================================================
# WHAT IS on_time_flag?
#   The CSV stores on_time as "Yes" or "No" (text).
#   To do math (like calculating percentages), we need numbers: 1 for Yes, 0 for No.
#
# WHY THIS MATTERS:
#   Once it is numeric, we can do df["on_time_flag"].mean() * 100
#   to get the on-time delivery percentage — a key KPI for any carrier.

print("\n--- STEP 4: Converting on_time to numeric (1 = Yes, 0 = No) ---")

# .map() replaces each value using a dictionary lookup
df["on_time_flag"] = df["on_time"].map({"Yes": 1, "No": 0})

print("on_time values mapped:")
print(df[["tracking_number", "on_time", "on_time_flag"]].head(6))


# =============================================================================
# STEP 5 — GROUP BY CARRIER AND COMPUTE SUMMARY STATISTICS
# =============================================================================
# WHAT IS groupby()?
#   groupby("carrier") splits the data into two groups: UPS and FedEx.
#   Then .agg() calculates statistics for each group.
#
# WHY THIS MATTERS:
#   This is the core of carrier performance reporting.
#   SwifTrade uses summaries like this to decide which carrier to route
#   future shipments through and which to renegotiate rates with.

print("\n--- STEP 5: Grouping by carrier and computing summary ---")

# Similarly convert damage to numeric: "Yes" = 1, "No" = 0
df["damage_flag"] = df["damage"].map({"Yes": 1, "No": 0})

# agg() with named aggregations: new_column_name = (source_column, function)
summary = df.groupby("carrier").agg(
    total_shipments        = ("tracking_number",  "count"),
    total_spend            = ("billed_cost",       "sum"  ),
    average_quoted_cost    = ("quoted_cost",       "mean" ),
    average_billed_cost    = ("billed_cost",       "mean" ),
    average_invoice_variance = ("invoice_variance","mean" ),
    on_time_percentage     = ("on_time_flag",      "mean" ),
    damage_rate            = ("damage_flag",       "mean" ),
).round(2)

# Convert on_time_percentage and damage_rate from decimals to percentages
summary["on_time_percentage"] = (summary["on_time_percentage"] * 100).round(1)
summary["damage_rate"]        = (summary["damage_rate"]        * 100).round(1)


# =============================================================================
# STEP 6 — SORT BY LOWEST AVERAGE BILLED COST
# =============================================================================
# Sorting puts the cheapest carrier first.
# ascending=True means lowest value appears at the top.

print("\n--- STEP 6: Sorting by lowest average billed cost ---")

summary = summary.sort_values("average_billed_cost", ascending=True)

print("\nCarrier Performance Summary:")
print(summary.to_string())


# =============================================================================
# STEP 7 — SAVE SUMMARY TO CSV
# =============================================================================
# to_csv() exports the summary DataFrame to a new CSV file.
# index=True keeps the carrier name as the first column (it is the index here).

summary.to_csv("summary_by_carrier.csv", index=True)
print("\n✓ Saved: summary_by_carrier.csv")


# =============================================================================
# STEP 8 — PRINT BUSINESS CONCLUSIONS
# =============================================================================
# This is the "so what?" step — translating numbers into plain English.
# In the internship, you would present these insights to a finance or
# operations manager who may not know Python at all.

print("\n" + "=" * 60)
print("  BUSINESS CONCLUSIONS")
print("=" * 60)

# Identify which carrier has the lower average billed cost
cheaper_carrier     = summary["average_billed_cost"].idxmin()
more_reliable       = summary["on_time_percentage"].idxmax()
lower_damage        = summary["damage_rate"].idxmin()

ups_avg   = summary.loc["UPS",   "average_billed_cost"]
fedex_avg = summary.loc["FedEx", "average_billed_cost"]
ups_ot    = summary.loc["UPS",   "on_time_percentage"]
fedex_ot  = summary.loc["FedEx", "on_time_percentage"]
ups_dmg   = summary.loc["UPS",   "damage_rate"]
fedex_dmg = summary.loc["FedEx", "damage_rate"]
ups_var   = summary.loc["UPS",   "average_invoice_variance"]
fedex_var = summary.loc["FedEx", "average_invoice_variance"]

print(f"\n1. COST:     {cheaper_carrier} is cheaper on average.")
print(f"             UPS avg billed: ${ups_avg:.2f} | FedEx avg billed: ${fedex_avg:.2f}")

print(f"\n2. ON-TIME:  {more_reliable} has better on-time delivery.")
print(f"             UPS on-time: {ups_ot}% | FedEx on-time: {fedex_ot}%")

print(f"\n3. DAMAGE:   {lower_damage} has a lower damage rate.")
print(f"             UPS damage: {ups_dmg}% | FedEx damage: {fedex_dmg}%")

print(f"\n4. VARIANCE: Average invoice overbilling:")
print(f"             UPS: +${ups_var:.2f} | FedEx: +${fedex_var:.2f}")

print(f"\n5. FLAGGED:  {flagged_count} of {total_count} shipments had variance > $1.00")
print(f"             These should be reviewed for billing disputes.")

print("\n" + "=" * 60)
print("  Analysis complete.")
print("=" * 60)
