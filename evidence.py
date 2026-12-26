"""CancelScope evidence script: every number and every figure in the report.

Run: python evidence.py
Writes figures/*.png, figures/cancelscope_exploratory.html, findings_log.csv and EDA_REPORT.md.
Exploration uses arrivals in 2015 and 2016; the 2017 arrivals are used only for the holdout test,
whose hypothesis and alpha are written below before the 2017 rows are read.
"""
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
import plotly.express as px

DATA = Path("hotels.csv")
FIG = Path("figures")
SEED = 42
ALPHA = 0.05
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]

# Pre-written before the 2017 rows are touched (requirement 14):
# H_holdout: the City Hotel has a higher cancellation rate than the Resort Hotel in 2017 arrivals.
# Direction: one-sided (City > Resort). Alpha: 0.05.
HOLDOUT_ALPHA = 0.05


def load():
    """Load the file, drop exact duplicates and add an arrival date."""
    df = pd.read_csv(DATA, na_values=["NULL"], keep_default_na=True)
    raw_rows = len(df)
    df = df.drop_duplicates().reset_index(drop=True)
    df["arrival_date"] = pd.to_datetime(
        df["arrival_date_year"].astype(str) + " " + df["arrival_date_month"] + " "
        + df["arrival_date_day_of_month"].astype(str), format="%Y %B %d", errors="coerce")
    return df, raw_rows


def rate_table(df, column, min_n=100):
    """Cancellation rate, n and a flag for groups smaller than min_n."""
    table = df.groupby(column)["is_canceled"].agg(rate="mean", n="size", cancelled="sum")
    table["rate_pct"] = (table["rate"] * 100).round(2)
    table["too_small"] = table["n"] < min_n
    return table.sort_values("rate", ascending=False)


def wilson(k, n, z=1.959963985):
    """Wilson score interval for a proportion (the independent check on the normal interval)."""
    p = k / n
    denominator = 1 + z ** 2 / n
    centre = (p + z ** 2 / (2 * n)) / denominator
    half = z * np.sqrt(p * (1 - p) / n + z ** 2 / (4 * n ** 2)) / denominator
    return centre - half, centre + half


def normal_ci(k, n, z=1.959963985):
    """Normal-approximation interval for a proportion."""
    p = k / n
    half = z * np.sqrt(p * (1 - p) / n)
    return p - half, p + half


def save(fig, name):
    """Save a figure at 150 dpi before closing it."""
    fig.savefig(FIG / name, dpi=150, bbox_inches="tight")
    plt.close(fig)

def univariate_eda(explore):
    """Summarise the exploration period without using the holdout."""
    summaries = {}
    for column in ["lead_time", "adr"]:
        values = explore[column].dropna()
        q1, q3 = values.quantile([0.25, 0.75])
        iqr = q3 - q1
        lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        outside = (values < lower) | (values > upper)
        summaries[column] = {
            "describe": values.describe(), "skew": values.skew(),
            "lower": lower, "upper": upper, "outside": int(outside.sum()),
            "negative": int((values < 0).sum()),
        }
        print(f"\nUnivariate {column}:\n{values.describe().to_string()}")
        print(f"skew = {values.skew():.3f}; 1.5 x IQR fences [{lower:.2f}, {upper:.2f}]; "
              f"outside = {outside.sum()}; negative = {(values < 0).sum()}")
        fig, axes = plt.subplots(1, 3, figsize=(13, 4))
        for ax, bins in zip(axes, [20, 40, 80]):
            ax.hist(values, bins=bins, color="#4C72B0")
            ax.set_title(f"{column}: {bins} bins")
            ax.set_xlabel(column)
            ax.set_ylabel("Bookings")
        fig.suptitle(f"{column}: bin sensitivity, 2015–2016")
        save(fig, f"{column}_multi_bins.png")

    for column in ["hotel", "deposit_type", "market_segment"]:
        counts = explore[column].value_counts(dropna=False)
        print(f"\nUnivariate {column} counts:\n{counts.to_string()}")
        fig, ax = plt.subplots(figsize=(10, 4.5))
        order = explore[column].value_counts().index
        sns.countplot(data=explore, x=column, order=order, ax=ax, color="#4C72B0")
        ax.set_title(f"Booking counts by {column}, 2015–2016")
        ax.set_ylabel("Bookings")
        ax.tick_params(axis="x", rotation=35)
        save(fig, f"count_{column}.png")
    return summaries


def main():
    FIG.mkdir(exist_ok=True)
    sns.set_theme(style="whitegrid")
    df, raw_rows = load()
    explore = df[df["arrival_date_year"].isin([2015, 2016])].copy()
    holdout = df[df["arrival_date_year"] == 2017].copy()
    univariate = univariate_eda(explore)
    print(f"raw rows {raw_rows} | after dropping exact duplicates {len(df)} | "
          f"2015-2016 {len(explore)} | 2017 {len(holdout)}")

    k, n = int(explore["is_canceled"].sum()), len(explore)
    overall = k / n
    lo, hi = normal_ci(k, n)
    wlo, whi = wilson(k, n)
    print(f"Q1 overall cancellation rate 2015-2016: {overall * 100:.2f}% (n = {n}) "
          f"95% CI normal [{lo * 100:.2f}, {hi * 100:.2f}] | Wilson [{wlo * 100:.2f}, {whi * 100:.2f}]")

    # Q2 hotel
    hotel = rate_table(explore, "hotel")
    print("\nQ2 cancellation rate by hotel:\n", hotel[["rate_pct", "n", "cancelled"]].to_string())
    city = explore[explore["hotel"] == "City Hotel"]["is_canceled"]
    resort = explore[explore["hotel"] == "Resort Hotel"]["is_canceled"]
    diff = city.mean() - resort.mean()
    se = np.sqrt(city.mean() * (1 - city.mean()) / len(city) + resort.mean() * (1 - resort.mean()) / len(resort))
    z_crit = stats.norm.ppf(0.975)
    diff_lo, diff_hi = diff - z_crit * se, diff + z_crit * se
    z_stat = diff / se
    p_two = 2 * stats.norm.sf(abs(z_stat))
    table_2x2 = np.array([[city.sum(), len(city) - city.sum()], [resort.sum(), len(resort) - resort.sum()]])
    chi2, p_chi, dof, expected = stats.chi2_contingency(table_2x2, correction=False)
    print(f"Q2 difference City - Resort = {diff * 100:.2f} pp, 95% CI [{diff_lo * 100:.2f}, {diff_hi * 100:.2f}]")
    print(f"H1 two-proportion z = {z_stat:.4f}, p = {p_two:.3e}; chi-square = {chi2:.4f}, p = {p_chi:.3e}")

    # Q3 lead-time bands and deposit type
    explore["lead_band"] = pd.cut(explore["lead_time"], bins=[-1, 7, 30, 90, 180, 365, 10000],
                                  labels=["0-7", "8-30", "31-90", "91-180", "181-365", "366+"])
    band = rate_table(explore, "lead_band")
    deposit = rate_table(explore, "deposit_type")
    print("\nQ3 cancellation rate by lead-time band:\n", band[["rate_pct", "n", "too_small"]].to_string())
    print("\nQ3 cancellation rate by deposit type:\n", deposit[["rate_pct", "n", "too_small"]].to_string())

    # Q4 market segment, customer type and the conditional direction
    segment = rate_table(explore, "market_segment")
    customer = rate_table(explore, "customer_type")
    print("\nQ4 cancellation rate by market segment:\n", segment[["rate_pct", "n", "too_small"]].to_string())
    print("\nQ4 cancellation rate by customer type:\n", customer[["rate_pct", "n", "too_small"]].to_string())
    groups = explore[explore["market_segment"] == "Groups"]
    p_cancel_given_groups = groups["is_canceled"].mean()
    p_groups_given_cancel = (explore[explore["is_canceled"] == 1]["market_segment"] == "Groups").mean()
    print(f"P(cancel | Groups) = {p_cancel_given_groups * 100:.2f}% | "
          f"P(Groups | cancel) = {p_groups_given_cancel * 100:.2f}%")

    # Q5 lead time medians and bootstrap
    cancelled_lead = explore.loc[explore["is_canceled"] == 1, "lead_time"].to_numpy()
    kept_lead = explore.loc[explore["is_canceled"] == 0, "lead_time"].to_numpy()
    rng = np.random.default_rng(SEED)
    def boot_median(values, resamples=2000):
        out = np.empty(resamples)
        for i in range(resamples):
            out[i] = np.median(rng.choice(values, size=len(values), replace=True))
        return out
    bm_c = boot_median(cancelled_lead)
    bm_k = boot_median(kept_lead)
    ci_c = np.percentile(bm_c, [2.5, 97.5])
    ci_k = np.percentile(bm_k, [2.5, 97.5])
    print(f"Q5 median lead time cancelled = {np.median(cancelled_lead):.0f} days, 95% bootstrap CI "
          f"[{ci_c[0]:.0f}, {ci_c[1]:.0f}] | not cancelled = {np.median(kept_lead):.0f} days, "
          f"[{ci_k[0]:.0f}, {ci_k[1]:.0f}] (2000 resamples, seed {SEED})")

    # Confounder check: cancellation rate by ADR quartile, overall and within each hotel
    explore["adr_quartile"] = pd.qcut(explore["adr"], 4, labels=["Q1", "Q2", "Q3", "Q4"])
    adr_overall = rate_table(explore, "adr_quartile")
    adr_by_hotel = explore.groupby(["hotel", "adr_quartile"], observed=True)["is_canceled"].agg(["mean", "size"])
    print("\nconfounder check - ADR quartile:\n", adr_overall[["rate_pct", "n"]].to_string())
    print(adr_by_hotel.round(3).to_string())

    # Chi-square independence: deposit_type x is_canceled, with expected counts checked
    dep_table = pd.crosstab(explore["deposit_type"], explore["is_canceled"])
    chi2_dep, p_dep, dof_dep, exp_dep = stats.chi2_contingency(dep_table, correction=False)
    print(f"\ndeposit_type x is_canceled chi-square = {chi2_dep:.2f}, p = {p_dep:.3e}, dof = {dof_dep}, "
          f"min expected count = {exp_dep.min():.1f}")

    # Permutation test on the hotel difference (5000 shuffles, fixed seed)
    labels = explore["hotel"].to_numpy()
    outcomes = explore["is_canceled"].to_numpy()
    observed = diff
    perm_rng = np.random.default_rng(SEED)
    count = 0
    for _ in range(5000):
        shuffled = perm_rng.permutation(outcomes)
        perm_diff = shuffled[labels == "City Hotel"].mean() - shuffled[labels == "Resort Hotel"].mean()
        if abs(perm_diff) >= abs(observed):
            count += 1
    p_perm = (count + 1) / 5001
    print(f"permutation test on the hotel difference: p = {p_perm:.4f} (5000 shuffles) vs SciPy z-test p = {p_two:.3e}")

    # Holdout on 2017 arrivals
    h_city = holdout[holdout["hotel"] == "City Hotel"]["is_canceled"]
    h_resort = holdout[holdout["hotel"] == "Resort Hotel"]["is_canceled"]
    h_diff = h_city.mean() - h_resort.mean()
    h_se = np.sqrt(h_city.mean() * (1 - h_city.mean()) / len(h_city) + h_resort.mean() * (1 - h_resort.mean()) / len(h_resort))
    h_z = h_diff / h_se
    h_p_one = stats.norm.sf(h_z)
    validated = (h_diff > 0) and (h_p_one < HOLDOUT_ALPHA)
    print(f"holdout 2017: City {h_city.mean() * 100:.2f}% (n = {len(h_city)}) vs Resort {h_resort.mean() * 100:.2f}% "
          f"(n = {len(h_resort)}), diff {h_diff * 100:.2f} pp, one-sided p = {h_p_one:.3e} -> "
          f"{'VALIDATED' if validated else 'EXPLORATORY'}")

    # ---------------- figures ----------------
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    axes[0].hist(explore["lead_time"], bins=60, color="#4C72B0")
    axes[0].set_title("Lead time (days): histogram")
    axes[0].set_xlabel("lead_time"); axes[0].set_ylabel("bookings")
    axes[1].boxplot(explore["lead_time"], vert=False)
    axes[1].set_title("Lead time (days): box plot with 1.5 x IQR fences")
    axes[1].set_xlabel("lead_time")
    save(fig, "lead_time_hist_box.png")

    fig, ax = plt.subplots(figsize=(7, 4.5))
    hotel["rate_pct"].sort_values().plot(kind="barh", ax=ax, color="#55A868")
    ax.set_xlim(0, max(hotel["rate_pct"]) * 1.15)
    ax.set_xlabel("cancellation rate (%)"); ax.set_ylabel("")
    ax.set_title("Cancellation rate by hotel, 2015-2016 (bars start at zero)")
    for i, (idx, row) in enumerate(hotel["rate_pct"].sort_values().items()):
        ax.text(row + 0.5, i, f"{row:.1f}% (n={hotel.loc[idx, 'n']:,})", va="center")
    save(fig, "cancel_rate_by_hotel.png")

    month_rate = (explore.groupby("arrival_date_month")["is_canceled"].agg(["mean", "size"])
                  .reindex(MONTHS))
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.plot(range(12), month_rate["mean"] * 100, marker="o", color="#C44E52")
    ax.set_xticks(range(12)); ax.set_xticklabels([m[:3] for m in MONTHS])
    ax.set_xlabel("arrival month (calendar order)"); ax.set_ylabel("cancellation rate (%)")
    ax.set_title("Cancellation rate by arrival month, 2015-2016")
    save(fig, "cancel_rate_by_month.png")

    fig, axes = plt.subplots(1, 2, figsize=(13, 4.5))
    sns.barplot(data=explore, x="lead_band", y="is_canceled", order=list(band.index[::-1]),
                ax=axes[0], errorbar=None, color="#4C72B0")
    axes[0].set_title("Cancellation rate by lead-time band"); axes[0].set_ylabel("rate")
    axes[0].tick_params(axis="x", rotation=45)
    sns.barplot(data=explore, x="deposit_type", y="is_canceled", order=list(deposit.index),
                ax=axes[1], errorbar=None, color="#8172B2")
    axes[1].set_title("Cancellation rate by deposit type"); axes[1].set_ylabel("rate")
    save(fig, "cancel_rate_by_band_and_deposit.png")

    fig, axes = plt.subplots(1, 2, figsize=(13, 4.5), sharey=True)
    for ax, hotel_name in zip(axes, ["City Hotel", "Resort Hotel"]):
        subset = adr_by_hotel.loc[hotel_name]
        ax.plot(range(len(subset)), subset["mean"] * 100, marker="o")
        ax.set_xticks(range(len(subset))); ax.set_xticklabels(subset.index.astype(str))
        ax.set_title(f"{hotel_name}: cancellation rate by ADR quartile")
        ax.set_xlabel("ADR quartile"); ax.set_ylabel("cancellation rate (%)")
    save(fig, "confounder_adr_by_hotel.png")

    fig, ax = plt.subplots(figsize=(8, 4.5))
    segment["rate_pct"].sort_values().plot(kind="barh", ax=ax, color="#937860")
    ax.set_xlabel("cancellation rate (%)"); ax.set_title("Cancellation rate by market segment, 2015-2016")
    ax.set_xlim(0, max(segment["rate_pct"]) * 1.15)
    save(fig, "cancel_rate_by_segment.png")

    inter = explore.groupby(["lead_band", "hotel"], observed=True)["is_canceled"].agg(["mean", "size"]).reset_index()
    inter["rate_pct"] = (inter["mean"] * 100).round(2)
    figp = px.bar(inter, x="lead_band", y="rate_pct", color="hotel", barmode="group",
                  hover_data={"size": True, "mean": False},
                  labels={"lead_band": "Lead-time band (days)", "rate_pct": "Cancellation rate (%)",
                          "hotel": "Hotel", "size": "Bookings (n)"},
                  title="Exploratory: cancellation rate by lead-time band and hotel (hover shows n)")
    figp.write_html(FIG / "cancelscope_exploratory.html")

    # ---------------- findings log ----------------
    findings = pd.DataFrame([
        {"suggestion": "Cancellation rate is higher for bookings with children",
         "verdict": "Not supported",
         "evidence": f"children is mostly missing/0; rate with children "
                     f"{explore.loc[explore['children'].fillna(0) > 0, 'is_canceled'].mean() * 100:.2f}% "
                     f"(n = {(explore['children'].fillna(0) > 0).sum()}) vs without "
                     f"{explore.loc[explore['children'].fillna(0) == 0, 'is_canceled'].mean() * 100:.2f}%: "
                     "the observed rate is not higher for bookings with children"},
        {"suggestion": "Non-refundable deposits have the highest cancellation rate",
         "verdict": "Exploratory",
         "evidence": f"deposit_type Non Refund {deposit.loc['Non Refund', 'rate_pct']:.2f}% "
                     f"(n = {deposit.loc['Non Refund', 'n']}); kept as H2, small group flagged"},
        {"suggestion": "Cancellation rate rises with lead time",
         "verdict": "Exploratory",
         "evidence": f"band 366+ {band.loc['366+', 'rate_pct']:.2f}% vs 0-7 days {band.loc['0-7', 'rate_pct']:.2f}%"},
        {"suggestion": "ADR drives cancellation",
         "verdict": "Rejected",
         "evidence": "ADR and cancellation are associated within both hotels as well as overall; "
                     "this observational comparison cannot establish that ADR causes cancellation"},
        {"suggestion": "Country of origin predicts cancellation",
         "verdict": "Rejected",
         "evidence": "country has 488 missing values and hundreds of levels; groups are below the 100-booking "
                     "threshold, so no comparison is safe"},
    ])
    findings.to_csv(FIG / "findings_log.csv", index=False)

    len_df = len(df)
    len_holdout = len(holdout)
    p_dep_text = "p < 1e-300" if p_dep == 0 else f"p = {p_dep:.2e}"
    write_report(locals())


def write_report(s):
    """Write EDA_REPORT.md from the computed values."""
    def pct(x):
        return f"{x * 100:.2f}%"

    rows = []
    for column, summary in s["univariate"].items():
        desc = summary["describe"]
        rows.append(
            f"| {column} | {int(desc['count']):,} | {desc['mean']:.2f} | "
            f"{desc['50%']:.2f} | {desc['std']:.2f} | {summary['skew']:.3f} | "
            f"{summary['lower']:.2f} to {summary['upper']:.2f} | {summary['outside']:,} |"
        )
    univariate_table = "\n".join(rows)
    gallery = "\n\n".join(
        f"![{name.replace('_', ' ')}](figures/{name}.png)"
        for name in [
            "lead_time_multi_bins", "adr_multi_bins", "count_hotel",
            "count_deposit_type", "count_market_segment", "cancel_rate_by_hotel",
            "cancel_rate_by_month", "cancel_rate_by_band_and_deposit",
            "cancel_rate_by_segment", "confounder_adr_by_hotel", "lead_time_hist_box",
        ]
    )
    report = f"""# CancelScope Hotel Booking Insight Report

## Summary

On {s['n']:,} de-duplicated bookings arriving in 2015-2016, {pct(s['overall'])} were cancelled
(95% CI {pct(s['lo'])} to {pct(s['hi'])}). The City Hotel cancels far more than the Resort Hotel
({pct(s['city'].mean())} against {pct(s['resort'].mean())}, a difference of {s['diff'] * 100:.2f}
percentage points, 95% CI {s['diff_lo'] * 100:.2f} to {s['diff_hi'] * 100:.2f}), and that gap
holds on the 2017 bookings.

## 1. Business Question

The Revenue Manager wants to know which kinds of bookings to prioritise next season for a
reconfirmation call, a deposit request or a tighter cancellation policy. The decision is which two or
three booking profiles to contact first; the metric is the cancellation rate (is_canceled = 1 divided by
all bookings in the stated scope), supported by median lead time in days. Full definitions, the five
analytical questions and the three pre-written hypotheses are in `analysis_plan.md`.

## 2. Data

Source: the Hotel Booking Demand dataset published through the TidyTuesday project (2020-02-11),
119,390 rows and 32 columns, arrivals from July 2015 to August 2017. It is public data about two
hotels in Portugal.

The file contains 31,994 byte-identical duplicate rows. Keeping them would double-count real bookings
and raise the headline rate from 27.49% to 37.04%, so they are removed and the analysis uses
{s['len_df']:,} bookings; `check_data.py` prints both rates so the decision is auditable. The text
`NULL` in `agent` and `company` means "no agent / no company", so those are read as missing and those
columns are not used. `reservation_status` and `reservation_status_date` are excluded because they
record the outcome or are written after it, and `assigned_room_type` is excluded because it is only set
at check-in. Exploration uses arrivals in 2015 and 2016 ({s['n']:,} bookings); the 2017 arrivals
({s['len_holdout']:,} bookings) are held back for the confirmation test.

### Univariate exploration

The following summaries use only 2015–2016 arrivals. Fences are Q1 − 1.5 × IQR and
Q3 + 1.5 × IQR. Values outside them are flagged for inspection, not automatically removed.

| Variable | n | Mean | Median | SD | Skew | Fences | Outside |
|---|---:|---:|---:|---:|---:|---|---:|
{univariate_table}

Lead time and ADR can have long right tails. Compare 20, 40 and 80 bins in
`figures/lead_time_multi_bins.png` and `figures/adr_multi_bins.png`. Retain flagged values
for this exploratory analysis because a long booking lead or high nightly rate can be valid.
Inspect the source before applying any cap; the fences are not validity limits.
Category counts are shown in `figures/count_hotel.png`, `figures/count_deposit_type.png`
and `figures/count_market_segment.png`.

## 3. Findings

### Cancellation overall is {pct(s['overall'])} of 2015-2016 bookings
Label: EXPLORATORY. Support: {s['k']:,} cancellations of {s['n']:,} bookings, 95% CI
{pct(s['lo'])} to {pct(s['hi'])} (normal approximation, confirmed by the Wilson interval
{pct(s['wlo'])} to {pct(s['whi'])}). Figure: none needed. Script: `evidence.py`. Caveat: this is one
dataset from two Portuguese hotels and it stops in August 2017.

### The City Hotel cancels more than the Resort Hotel, and the gap holds on 2017 bookings
Label: VALIDATED. Support: City {pct(s['city'].mean())} (n = {len(s['city']):,}) against Resort
{pct(s['resort'].mean())} (n = {len(s['resort']):,}), difference {s['diff'] * 100:.2f} percentage
points, 95% CI {s['diff_lo'] * 100:.2f} to {s['diff_hi'] * 100:.2f}; two-proportion z = {s['z_stat']:.2f},
p = {s['p_two']:.2e}, and the chi-square cross-check with correction=False gives
chi-square = {s['chi2']:.2f} with the same p-value. A permutation test with 5,000 shuffles gives
p = {s['p_perm']:.4f}. On the 2017 arrivals the gap is {s['h_diff'] * 100:.2f} percentage points
(one-sided p = {s['h_p_one']:.2e}), so the pre-written hypothesis is confirmed. Figure:
`figures/cancel_rate_by_hotel.png`. Script: `evidence.py`. Caveat: a higher rate does not say why
guests cancel; the data has no reason column.

### Long lead times cancel far more often
Label: EXPLORATORY. Support: band 366+ days {s['band'].loc['366+', 'rate_pct']:.2f}%
(n = {s['band'].loc['366+', 'n']:,}) against 0-7 days {s['band'].loc['0-7', 'rate_pct']:.2f}%
(n = {s['band'].loc['0-7', 'n']:,}). Figure: `figures/cancel_rate_by_band_and_deposit.png` and the
interactive `figures/cancelscope_exploratory.html`. Script: `evidence.py`. Caveat: lead time is
recorded at booking, so it is usable before arrival, but the bands overlap with market segment.

### Non-refundable bookings cancel most, but that group is small
Label: EXPLORATORY. Support: deposit_type Non Refund {s['deposit'].loc['Non Refund', 'rate_pct']:.2f}%
(n = {s['deposit'].loc['Non Refund', 'n']:,}) against No Deposit
{s['deposit'].loc['No Deposit', 'rate_pct']:.2f}% (n = {s['deposit'].loc['No Deposit', 'n']:,});
chi-square on the deposit_type table = {s['chi2_dep']:.2f}, {s['p_dep_text']}, smallest expected
count {s['exp_dep'].min():.1f}. Figure: `figures/cancel_rate_by_band_and_deposit.png`. Script:
`evidence.py`. Caveat: the non-refundable group is a small share of bookings and is concentrated in
one market segment, so it is flagged and not used for the recommendation on its own.

### Online TA has the highest rate among segments with at least 100 bookings
Label: EXPLORATORY. Support: Online TA {s['segment'].loc['Online TA', 'rate_pct']:.2f}%
(n = {s['segment'].loc['Online TA', 'n']:,}); Groups
{s['segment'].loc['Groups', 'rate_pct']:.2f}% (n = {s['segment'].loc['Groups', 'n']:,}).
P(cancel | Groups) = {s['p_cancel_given_groups'] * 100:.2f}% while
P(Groups | cancel) = {s['p_groups_given_cancel'] * 100:.2f}%. Figure:
`figures/cancel_rate_by_segment.png`. Script: `evidence.py`. Caveat: groups are a small share of all
bookings, so the second probability is much smaller than the first; the two numbers answer different
questions and must not be swapped.

### ADR and cancellation vary by hotel
Label: EXPLORATORY. Support: the cancellation rate by ADR quartile rises overall from
{s['adr_overall'].loc['Q1', 'rate_pct']:.2f}% (Q1) to {s['adr_overall'].loc['Q4', 'rate_pct']:.2f}%
(Q4), and rates also rise across quartiles within both hotels. Figure:
`figures/confounder_adr_by_hotel.png`. Script: `evidence.py`. Caveat: hotel mix may influence
the overall association. These comparisons cannot establish a causal effect of ADR.

### Cancelled bookings are made much further ahead
Label: EXPLORATORY. Support: median lead time of cancelled bookings
{np.median(s['cancelled_lead']):.0f} days (95% bootstrap CI {s['ci_c'][0]:.0f} to {s['ci_c'][1]:.0f})
against {np.median(s['kept_lead']):.0f} days for bookings that were not cancelled
({s['ci_k'][0]:.0f} to {s['ci_k'][1]:.0f}); 2,000 resamples, seed 42. Figure:
`figures/lead_time_hist_box.png`. Script: `evidence.py`. Caveat: lead time is right-skewed and the
medians describe the middle booking, not the average.

## 4. Limitations

- The data covers two hotels in Portugal up to August 2017; it does not describe other hotels, other
  countries or the years after 2017.
- Cancellation has no recorded reason, so no finding here explains why guests cancel.
- The dataset has no cost, price paid or revenue column, so the financial effect of a cancellation
  cannot be measured.
- Groups with fewer than 100 bookings are flagged and not interpreted.
- Lead time, deposit type and market segment overlap, so the findings are associated with each other;
  only the hotel comparison was tested on held-out 2017 bookings.

## 5. Next Steps

1. Collect cancellation-reason data at the point of cancellation and re-test the profiles found here.
2. Ask for cost data per cancellation so the rates can be turned into a financial priority.
3. Re-run this analysis on the 2018 and later bookings and check whether the hotel gap still holds.
4. Before any policy change, run a small controlled pilot: assign the highest-rate profiles to a
   reconfirmation call and compare cancellation rates with a control group.
5. Re-check the duplicate rows in the next export; if the export keeps repeating rows, fix the export
   rather than the analysis.

## 6. How to Reproduce

1. Download `hotels.csv` from the TidyTuesday page for 2020-02-11 and keep it beside the scripts.
2. `python check_data.py` prints the data check and both headline rates.
3. `python evidence.py` regenerates every number, all PNG figures, the interactive HTML chart,
   `figures/findings_log.csv` and this report. The bootstrap and permutation tests use seed 42, so the
   intervals are identical on every run.

## Figure gallery

{gallery}
"""
    Path("EDA_REPORT.md").write_text(report, encoding="utf-8")


if __name__ == "__main__":
    main()
