# CancelScope Hotel Booking Insight Report

## Summary

On 55,704 de-duplicated bookings arriving in 2015-2016, 24.97% were cancelled
(95% CI 24.62% to 25.33%). The City Hotel cancels far more than the Resort Hotel
(27.65% against 21.00%, a difference of 6.65
percentage points, 95% CI 5.94 to 7.37), and that gap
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
87,396 bookings; `check_data.py` prints both rates so the decision is auditable. The text
`NULL` in `agent` and `company` means "no agent / no company", so those are read as missing and those
columns are not used. `reservation_status` and `reservation_status_date` are excluded because they
record the outcome or are written after it, and `assigned_room_type` is excluded because it is only set
at check-in. Exploration uses arrivals in 2015 and 2016 (55,704 bookings); the 2017 arrivals
(31,692 bookings) are held back for the confirmation test.

### Univariate exploration

The following summaries use only 2015–2016 arrivals. Fences are Q1 − 1.5 × IQR and
Q3 + 1.5 × IQR. Values outside them are flagged for inspection, not automatically removed.

| Variable | n | Mean | Median | SD | Skew | Fences | Outside |
|---|---:|---:|---:|---:|---:|---|---:|
| lead_time | 55,704 | 72.07 | 43.00 | 80.67 | 1.553 | -142.50 to 261.50 | 1,976 |
| adr | 55,704 | 99.30 | 92.00 | 53.38 | 18.181 | -20.38 to 212.64 | 1,429 |

Lead time and ADR can have long right tails. Compare 20, 40 and 80 bins in
`figures/lead_time_multi_bins.png` and `figures/adr_multi_bins.png`. Retain flagged values
for this exploratory analysis because a long booking lead or high nightly rate can be valid.
Inspect the source before applying any cap; the fences are not validity limits.
Category counts are shown in `figures/count_hotel.png`, `figures/count_deposit_type.png`
and `figures/count_market_segment.png`.

## 3. Findings

### Cancellation overall is 24.97% of 2015-2016 bookings
Label: EXPLORATORY. Support: 13,912 cancellations of 55,704 bookings, 95% CI
24.62% to 25.33% (normal approximation, confirmed by the Wilson interval
24.62% to 25.34%). Figure: none needed. Script: `evidence.py`. Caveat: this is one
dataset from two Portuguese hotels and it stops in August 2017.

### The City Hotel cancels more than the Resort Hotel, and the gap holds on 2017 bookings
Label: VALIDATED. Support: City 27.65% (n = 33,309) against Resort
21.00% (n = 22,395), difference 6.65 percentage
points, 95% CI 5.94 to 7.37; two-proportion z = 18.17,
p = 8.93e-74, and the chi-square cross-check with correction=False gives
chi-square = 316.47 with the same p-value. A permutation test with 5,000 shuffles gives
p = 0.0002. On the 2017 arrivals the gap is 5.70 percentage points
(one-sided p = 8.88e-27), so the pre-written hypothesis is confirmed. Figure:
`figures/cancel_rate_by_hotel.png`. Script: `evidence.py`. Caveat: a higher rate does not say why
guests cancel; the data has no reason column.

### Long lead times cancel far more often
Label: EXPLORATORY. Support: band 366+ days 41.84%
(n = 282) against 0-7 days 8.59%
(n = 12,848). Figure: `figures/cancel_rate_by_band_and_deposit.png` and the
interactive `figures/cancelscope_exploratory.html`. Script: `evidence.py`. Caveat: lead time is
recorded at booking, so it is usable before arrival, but the bands overlap with market segment.

### Non-refundable bookings cancel most, but that group is small
Label: EXPLORATORY. Support: deposit_type Non Refund 93.01%
(n = 701) against No Deposit
24.14% (n = 54,919);
chi-square on the deposit_type table = 1770.58, p < 1e-300, smallest expected
count 21.0. Figure: `figures/cancel_rate_by_band_and_deposit.png`. Script:
`evidence.py`. Caveat: the non-refundable group is a small share of bookings and is concentrated in
one market segment, so it is flagged and not used for the recommendation on its own.

### Online TA has the highest rate among segments with at least 100 bookings
Label: EXPLORATORY. Support: Online TA 32.51%
(n = 31,046); Groups
26.41% (n = 3,385).
P(cancel | Groups) = 26.41% while
P(Groups | cancel) = 6.43%. Figure:
`figures/cancel_rate_by_segment.png`. Script: `evidence.py`. Caveat: groups are a small share of all
bookings, so the second probability is much smaller than the first; the two numbers answer different
questions and must not be swapped.

### ADR and cancellation vary by hotel
Label: EXPLORATORY. Support: the cancellation rate by ADR quartile rises overall from
16.59% (Q1) to 31.01%
(Q4), and rates also rise across quartiles within both hotels. Figure:
`figures/confounder_adr_by_hotel.png`. Script: `evidence.py`. Caveat: hotel mix may influence
the overall association. These comparisons cannot establish a causal effect of ADR.

### Cancelled bookings are made much further ahead
Label: EXPLORATORY. Support: median lead time of cancelled bookings
69 days (95% bootstrap CI 68 to 71)
against 34 days for bookings that were not cancelled
(34 to 35); 2,000 resamples, seed 42. Figure:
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

![lead time multi bins](figures/lead_time_multi_bins.png)

![adr multi bins](figures/adr_multi_bins.png)

![count hotel](figures/count_hotel.png)

![count deposit type](figures/count_deposit_type.png)

![count market segment](figures/count_market_segment.png)

![cancel rate by hotel](figures/cancel_rate_by_hotel.png)

![cancel rate by month](figures/cancel_rate_by_month.png)

![cancel rate by band and deposit](figures/cancel_rate_by_band_and_deposit.png)

![cancel rate by segment](figures/cancel_rate_by_segment.png)

![confounder adr by hotel](figures/confounder_adr_by_hotel.png)

![lead time hist box](figures/lead_time_hist_box.png)
