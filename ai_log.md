# AI log: prompt, reply and the three-way check

## The prompt (built from the schema and a describe() summary only, never raw rows)

```text
You are helping plan an exploratory analysis of a hotel booking dataset.

Columns and dtypes:
hotel (text: City Hotel / Resort Hotel), is_canceled (0/1, the outcome), lead_time (int, days),
arrival_date_year / arrival_date_month / arrival_date_day_of_month (text/int), stays_in_weekend_nights,
stays_in_week_nights, adults, children, babies (int), meal, country, market_segment,
distribution_channel (text), is_repeated_guest, previous_cancellations, previous_bookings_not_canceled,
reserved_room_type, assigned_room_type, booking_changes, deposit_type, agent, company (text),
days_in_waiting_list, customer_type (text), adr (float), required_car_parking_spaces,
total_of_special_requests (int), reservation_status, reservation_status_date (text)

Summary statistics (describe) for the numeric columns:
lead_time mean 104.0, std 106.9, min 0, 25% 18, 50% 69, 75% 160, max 737
adr mean 101.8, std 50.5, min -6.38, 25% 69.3, 50% 94.6, 75% 126.0, max 5400
children: 4 missing values; company: 112,593 missing values; agent: 16,340 missing values;
country: 488 missing values

Task: suggest 5 exploratory hypotheses about cancellation (is_canceled), each with the columns to use
and the chart to draw. Do not claim causes. Keep every group at 100 bookings or more.
```

## The reply (five suggestions, quoted as received)

1. Bookings with children cancel more often; use `children` and `is_canceled`, chart a bar of rate by
   whether children are present.
2. Non-refundable deposits cancel far more; use `deposit_type` and `is_canceled`, chart a bar of rate
   by deposit type.
3. Longer lead times cancel more; use `lead_time` in bands and `is_canceled`, chart rate by band.
4. Higher ADR drives more cancellation; use `adr` in quartiles and `is_canceled`, chart rate by quartile.
5. Country of origin predicts cancellation; use `country` and `is_canceled`, chart the top 15 countries.

## The three-way check of every suggestion

Each suggestion was checked three ways: (1) does the column exist and is it usable, (2) do the numbers
and the group sizes support it, (3) does the wording overclaim. The verdicts are also in
`figures/findings_log.csv`.

| # | Column exists? | Numbers and n | Wording | Verdict |
|---|---|---|---|---|
| 1 | yes (`children`, 4 missing) | compare the observed rates and counts in the findings log | the observed rate does not support the suggested direction | **Not supported** |
| 2 | yes (`deposit_type`) | true, but the non-refundable group is a small share of bookings | fine if the group size is stated | **Exploratory** |
| 3 | yes (`lead_time`) | strongly supported: 366+ days against 0-7 days | fine once bands are used instead of a raw correlation | **Exploratory** |
| 4 | yes (`adr`) | rates rise across quartiles within both hotels; hotel mix may affect the overall comparison | "drives" overclaims a cause | **Rejected** |
| 5 | yes (`country`, 488 missing) | hundreds of levels, most groups far below 100 bookings | "predicts" overclaims from an unadjusted comparison | **Rejected** |

Two suggestions were rejected and one was downgraded, each with the evidence recorded above. The
report only carries the two that survived the check, both labelled EXPLORATORY, and only the hotel
comparison was taken to the 2017 holdout test.
