# Monitoring Data Brief | Livelihoods

**Cox's Bazar (SYNTHETIC DATA)**

Reporting period: 2026-01-01 to 2026-12-01.

Unit of analysis: unique beneficiary HH (last visit).

## 1. Headline numbers

- 1261 beneficiary Hhs monitored in 22 locations (12 Rohingya camps, 10 host-community unions); 1387 visits after cleaning (126 were repeat visits and are not double-counted).
- 6,568 individuals reached with complete sex-and-age disaggregation (98.9% of HHs have complete age-sex data).
- Female-headed HH: 16.9%.

| population     | HHs  | individuals (age-sex disaggregated) | complete age-sex data | female-headed HH |
| -------------- | ---- | ----------------------------------- | --------------------- | ---------------- |
| Host Community | 404  | 1958                                | 99.5%                 | 13.9%            |
| Rohingya Camp  | 857  | 4610                                | 98.6%                 | 18.3%            |
| Total          | 1261 | 6568                                | 98.9%                 | 16.9%            |

## 2. Geographic distribution of monitoring records

- Usable GPS for 1144 of 1261 HHs (91%); the rest are excluded from point maps (see section 6).
- The monitoring centre of gravity is 3.2 km north of the caseload's centre of gravity: monitoring is concentrated in the northern Ukhia camps; the three best-covered locations hold 33% of all monitored households.

| upazila | population_type | registered_bnf_hh | target_sample_hh | HHs_monitored | coverage_ratio |
| ------- | --------------- | ----------------- | ---------------- | ------------- | -------------- |
| Teknaf  | Host Community  | 3050              | 244              | 160           | 66%            |
| Teknaf  | Rohingya Camp   | 2900              | 232              | 86            | 37%            |
| Ukhia   | Host Community  | 3350              | 268              | 244           | 91%            |
| Ukhia   | Rohingya Camp   | 11250             | 900              | 771           | 86%            |

## 3. Camp vs. Host Community Coverage

- Overall coverage is similar - camps 76%, host community 79% of target - but this hides a large geographic gap: Teknaf camps reach only 37% of target against 86% in Ukhia camps.
- 6 of 12 camps and 4 of 10 host-community unions have insufficient monitoring data.

| population_type | locations | registered_bnf_hh | target_sample_hh | HHs_monitored | coverage_ratio | locations_insufficient |
| --------------- | --------- | ----------------- | ---------------- | ------------- | -------------- | ---------------------- |
| Host Community  | 10        | 6400              | 512              | 404           | 79%            | 4                      |
| Rohingya Camp   | 12        | 14150             | 1132             | 857           | 76%            | 6                      |

## 4. Locations with insufficient monitoring data

Rule: coverage < 70% of target, or < 80% usable GPS. A location with fewer than 30 valid FCS records is not reported separately.

| location_name      | population_type | access_level | HHs_monitored | target_sample_hh | coverage_ratio | additional_hh_needed | reason                                                                               |
| ------------------ | --------------- | ------------ | ------------- | ---------------- | -------------- | -------------------- | ------------------------------------------------------------------------------------ |
| Camp 17            | Rohingya Camp   | Difficult    | 0             | 64               | 0%             | 45                   | No monitoring records at all                                                         |
| Jaliapalong        | Host Community  | Difficult    | 5             | 40               | 12%            | 23                   | coverage 12% of target (5/40 HH); n=5 valid FCS (<30): no location-level estimate    |
| Camp 24 (Leda)     | Rohingya Camp   | Difficult    | 23            | 104              | 22%            | 50                   | coverage 22% of target (23/104 HH); n=22 valid FCS (<30): no location-level estimate |
| Sabrang            | Host Community  | Difficult    | 8             | 34               | 24%            | 16                   | coverage 24% of target (8/34 HH); n=6 valid FCS (<30): no location-level estimate    |
| Baharchhara        | Host Community  | Difficult    | 10            | 38               | 26%            | 17                   | coverage 26% of target (10/38 HH); n=9 valid FCS (<30): no location-level estimate   |
| Camp 20 Ext        | Rohingya Camp   | Difficult    | 16            | 48               | 33%            | 18                   | coverage 33% of target (16/48 HH); n=13 valid FCS (<30): no location-level estimate  |
| Camp 26 (Nayapara) | Rohingya Camp   | Difficult    | 63            | 128              | 49%            | 27                   | coverage 49% of target (63/128 HH)                                                   |
| Camp 15            | Rohingya Camp   | Moderate     | 68            | 112              | 61%            | 11                   | coverage 61% of target (68/112 HH)                                                   |
| Camp 6             | Rohingya Camp   | Moderate     | 46            | 70               | 66%            | 3                    | coverage 66% of target (46/70 HH)                                                    |
| Whykong            | Host Community  | Moderate     | 41            | 60               | 68%            | 1                    | coverage 68% of target (41/60 HH)                                                    |

## 5. Market access and Food Security

- Households farther from a market have lower Food Consumption Scores: Spearman rho = -0.41 in host communities, -0.17 in camps, but only -0.11 when the two groups are pooled.
- The pooled estimate is weak because camps are closer to markets yet poorer: a model on distance alone gives -0.78 FCS points per km, while controlling for population group, income, IGA participation and cultivation gives -1.81 points per km (95% CI about +/-0.33).
- This is an association in cross-sectional monitoring data, not proof that distance causes food insecurity.

| market_band | n   | mean_fcs | pct_poor_or_borderline |
| ----------- | --- | -------- | ---------------------- |
| < 1 km      | 195 | 38.10    | 43%                    |
| 1-3 km      | 609 | 37.70    | 43%                    |
| 3-5 km      | 182 | 35.30    | 53%                    |
| > 5 km      | 114 | 33.00    | 61%                    |

## 6. Data Quality

- 9% of visits cannot be used for GPS mapping (missing, far from location, copy-pasted or accuracy > 50 m).
- Enumerator E07 has the highest share of unreliable interviews (69% straight-lined or < 10 min).
- 28 cleaning decisions are documented in "reports/decision_log.csv".

| check                                   | visits_flagged | share_of_visits |
| --------------------------------------- | -------------- | --------------- |
| Invalid survey date                     | 7              | 0.5%            |
| HH size differs from age-sex sum        | 29             | 2.1%            |
| Travel time inconsistent with distance  | 3              | 0.2%            |
| Crop yield outlier                      | 8              | 0.6%            |
| FCS straight-lining                     | 49             | 3.5%            |
| Interview shorter than 10 min           | 90             | 6.5%            |
| No usable GPS coordinates               | 42             | 3.0%            |
| GPS far from recorded location          | 10             | 0.7%            |
| Copy-pasted GPS                         | 20             | 1.4%            |
| GPS accuracy > 50 m                     | 57             | 4.1%            |
| Not usable for mapping (any GPS reason) | 129            | 9.3%            |

## 7. Recommended actions (rule-based, for field-team review)

1. Prioritise catch-up monitoring in Camp 17, Jaliapalong, Camp 24 (Leda), Sabrang, Baharchhara, Camp 20 Ext (critical gaps, 169 more households needed to reach 70% of target).
2. Re-balance sampling between Ukhia and Teknaf: Teknaf camps hold 2,900 registered households but only 7% of monitoring records.
3. Supervise enumerator E07: re-visit a sample of their households before their FCS data is used in reporting.
4. Enforce GPS rules in the data-collection form (accuracy constraint <= 30 m, block 0,0 and out-of-district coordinates, require location confirmation).
5. Verify flagged yield and area outliers with the field team before reporting crop productivity.
6. Report food security by population group and by market-distance band, not as a single pooled figure.

## 8. Limitations

- Synthetic data; coordinates are approximate and not real household locations.
- Monitoring households are a target-based sample, not a random sample: results describe monitored households only.
- FCS thresholds (21/35) are the standard WFP cut-offs; confirm the cut-offs agreed with the country office.
- Income is converted at a planning rate of 122 BDT/USD.
