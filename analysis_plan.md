# Analysis Plan: CancelScope Hotel Booking Insight Report

## Business problem (the manager's own words)

> "Cancellations are hurting us. Fix it!"

Owner of the request: the Revenue Manager of Hotel Insight Group (a fictional training company that
runs a City Hotel and a Resort Hotel). She does not want a prediction model. She must decide which
kinds of bookings to prioritise next season for a reconfirmation call, a deposit request or a tighter
cancellation policy.

## Decision to support

Choose, for the next season, the two or three booking profiles (hotel, lead-time band, deposit type,
market segment) that should receive a reconfirmation call or a deposit request first, because their
cancellation rate is highest and the difference is larger than its uncertainty.

## Metric definitions

- **Cancellation rate** = bookings with `is_canceled = 1` divided by all bookings in the stated scope.
  Scope is stated with every number: exploration uses arrivals in 2015 and 2016; the holdout test
  uses arrivals in 2017.
- **Median lead time (days)** = median of `lead_time` for the stated group (cancelled or not
  cancelled). Used as the second metric because it describes how far ahead the two groups book.
- **Difference in cancellation rate** = rate in group A minus rate in group B, in percentage points,
  with a 95% confidence interval from the unpooled standard error.

## Analytical questions

**Q1.** What is the overall cancellation rate of bookings arriving in 2015-2016, and how uncertain is
it? (metric: cancellation rate; scope: 2015-2016 arrivals; comparison: 95% confidence interval)

**Q2.** Does the cancellation rate differ between the City Hotel and the Resort Hotel, and by how
much? (metric: cancellation rate; scope: 2015-2016; split: hotel)

**Q3.** How does the cancellation rate change across lead-time bands and across deposit types, and are
the groups big enough to compare? (metric: cancellation rate with n; scope: 2015-2016; split:
`lead_time` in bands, `deposit_type`)

**Q4.** Which market segment and customer type cancel most, and is the ranking the same inside each
hotel? (metric: cancellation rate; scope: 2015-2016; split: market_segment, customer_type, then
stratified by hotel as the confounder check)

**Q5.** Does the lead time of cancelled bookings differ from non-cancelled bookings?
(metric: median lead time; scope: 2015-2016; split: is_canceled)

**Questions the data cannot answer:** the cost of a cancellation to the hotel (no price paid, no cost
column), the guest's reason for cancelling (no reason column), and anything about bookings made after
August 2017 (the file ends there). These are named here so they are not guessed at later.

## Hypotheses (exploratory, not conclusions)

**H1 (exploratory, not a conclusion)** - linked to Q2: the City Hotel has a higher cancellation rate
than the Resort Hotel in 2015-2016 arrivals.

**H2 (exploratory, not a conclusion)** - linked to Q3: bookings with a non-refundable deposit have a
higher cancellation rate than bookings with no deposit.

**H3 (exploratory, not a conclusion)** - linked to Q4: the cancellation rate differs across market
segments, with Groups highest.

All three are written before any chart is drawn. Only H1 is taken forward to the 2017 holdout test, and
its alpha is fixed at 0.05 before the 2017 rows are touched.

## Columns excluded from the analysis, and why

- `reservation_status` - it records the outcome itself (Cancelled / Check-Out / No-Show), so using it
  would leak the answer into the analysis.
- `reservation_status_date` - it is written when the booking ends, which happens after the outcome, so
  it cannot be used to explain the outcome.
- `assigned_room_type` - it is set at check-in for guests who arrive, so it is unknown for the
  bookings that cancelled and would bias any comparison.

## Data check

See the printed output of `check_data.py` and the Data section of `EDA_REPORT.md`. Headline facts:
119,390 rows and 32 columns; the file uses the text `NULL` in `agent` and `company` to mean "not
applicable" (a booking made without an agent or a company), so those are read as missing and the
columns are not used as predictors. Duplicate rows are reported with and without, and the decision on
them is stated in the report. Arrival dates run from July 2015 to August 2017.
