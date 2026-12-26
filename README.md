# CancelScope Hotel Booking Insight Report

A reproducible EDA and hypothesis-testing report on hotel bookings, written as Independent Project 3
for AMIT Learning's AI-Powered Data Science & Machine Learning programme. The question: which kinds of
bookings should the Revenue Manager prioritise next season for a reconfirmation call, a deposit request
or a tighter cancellation policy?

## Folder structure

```text
cancelscope/
  hotels.csv                      the raw public dataset (not edited)
  analysis_plan.md                problem, decision, metrics, five questions, three hypotheses, Data check
  check_data.py                   data check: shape, dtypes, missing, duplicates, both headline rates
  evidence.py                     every number, every figure, the findings log and EDA_REPORT.md
  EDA_REPORT.md                   the insight report
  ai_log.md                       the prompt, the AI reply and the three-way check of each suggestion
  figures/
    count_hotel.png               univariate booking counts
    count_deposit_type.png        univariate deposit counts
    count_market_segment.png      univariate segment counts
    lead_time_multi_bins.png      bin sensitivity for lead time
    adr_multi_bins.png            bin sensitivity for ADR
    findings_log.csv              verdict for every AI suggestion
    lead_time_hist_box.png
    cancel_rate_by_hotel.png
    cancel_rate_by_month.png
    cancel_rate_by_band_and_deposit.png
    cancel_rate_by_segment.png
    confounder_adr_by_hotel.png
    cancelscope_exploratory.html  interactive Plotly chart
```

## Packages

Python 3 with `pandas`, `numpy`, `matplotlib`, `seaborn`, `scipy` and `plotly`. No other packages are
needed and no API key is used.

## The one command that regenerates everything

```bash
python evidence.py
```

It rewrites every figure in `figures/`, `figures/findings_log.csv` and `EDA_REPORT.md`, and prints every
number quoted in the report. `python check_data.py` prints the data check on its own. Both scripts use a
fixed seed (42) for the bootstrap and the permutation test, so repeated runs give identical intervals.

## Where to get hotels.csv

Download `hotels.csv` from the TidyTuesday repository for the week of 2020-02-11 and keep it in this
folder:

The Git repository excludes the raw CSV. Download it before running either script.

<https://github.com/rfordatascience/tidytuesday/tree/master/data/2020/2020-02-11>

## Data source and citation

Hotel Booking Demand dataset, published through the TidyTuesday project (week of 2020-02-11).
Original publication: Nuno Antonio, Ana de Almeida and Luis Nunes, "Hotel booking demand datasets",
*Data in Brief*, volume 22, 2019, pages 41-49.

The file has 119,390 rows and 32 columns covering two hotels in Portugal with arrivals from July 2015
to August 2017. It contains 31,994 byte-identical duplicate rows; `check_data.py` reports the headline
cancellation rate with and without them (37.04% against 27.49%) and the analysis uses the de-duplicated
rows.

## Key numbers

- Cancellation rate, arrivals in 2015-2016: 24.97% of 55,704 bookings (95% CI 24.62% to 25.33%).
- City Hotel 27.65% against Resort Hotel 21.00%: a difference of 6.65 percentage points
  (95% CI 5.94 to 7.37), confirmed on the 2017 arrivals, so the finding is labelled VALIDATED.
- Median lead time: 69 days for cancelled bookings (95% bootstrap CI 68 to 71) against 34 days
  (34 to 35) for bookings that were not cancelled.
