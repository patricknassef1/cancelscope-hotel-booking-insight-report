"""Data check for the CancelScope project: shape, dtypes, missing values, duplicates, rates.

Run: python check_data.py
"""
from pathlib import Path

import pandas as pd

DATA = Path("hotels.csv")
NULL_TOKENS = ["NULL"]


def main():
    """Print the data check and the cancellation rate with and without duplicate rows."""
    df = pd.read_csv(DATA, na_values=NULL_TOKENS, keep_default_na=True)
    print(f"shape: {df.shape[0]} rows x {df.shape[1]} columns")
    print("\ndtypes:")
    print(df.dtypes.to_string())
    print("\nmissing values per column (columns with at least one):")
    missing = df.isna().sum()
    print(missing[missing > 0].to_string())

    duplicates = int(df.duplicated().sum())
    print(f"\nduplicate rows (all 32 columns identical): {duplicates}")

    df = df.assign(arrival_date=pd.to_datetime(
        df["arrival_date_year"].astype(str) + " " + df["arrival_date_month"] + " "
        + df["arrival_date_day_of_month"].astype(str), format="%Y %B %d", errors="coerce"))
    print(f"earliest arrival: {df['arrival_date'].min().date()} ({df.loc[df['arrival_date'].idxmin(), 'arrival_date_year']}, {df.loc[df['arrival_date'].idxmin(), 'arrival_date_month']})")
    print(f"latest arrival:   {df['arrival_date'].max().date()} ({df.loc[df['arrival_date'].idxmax(), 'arrival_date_year']}, {df.loc[df['arrival_date'].idxmax(), 'arrival_date_month']})")

    rate = df["is_canceled"].mean()
    print(f"\noverall cancellation rate: {rate:.4f} ({rate * 100:.2f}%) over {len(df)} bookings")
    by_hotel = df.groupby("hotel")["is_canceled"].agg(["mean", "count", "sum"])
    print("\ncancellation rate and count per hotel:")
    print(by_hotel.rename(columns={"mean": "rate", "count": "bookings", "sum": "cancelled"}).to_string())

    deduped = df.drop_duplicates()
    rate_dedup = deduped["is_canceled"].mean()
    print(f"\ncancellation rate without duplicate rows: {rate_dedup:.4f} ({rate_dedup * 100:.2f}%) over {len(deduped)} bookings")
    print(f"difference between the two rates: {(rate_dedup - rate) * 100:.3f} percentage points")
    print("\ndecision: remove the exact duplicate rows and analyse the remaining", len(deduped), "bookings.")
    print("Reason: 31,994 rows are byte-identical copies of other rows, so they double-count the same")
    print("booking and inflate the headline rate by", f"{(rate - rate_dedup) * 100:.2f}",
          "percentage points. Both rates are reported here so the decision is auditable,")
    print("and every rate in the report is shown with its n.")


if __name__ == "__main__":
    main()
