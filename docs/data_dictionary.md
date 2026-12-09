# Data dictionary

## `data/raw/location_reference.csv` (sampling frame, 22 rows)
| Column | Description |
|---|---|
| location_id | Join key (CMP-xx camps, HST-xx host-community unions) |
| location_name, population_type, upazila | Names and group (Rohingya Camp / Host Community; Ukhia / Teknaf) |
| centroid_lat, centroid_lon | Approximate location centre (WGS84, EPSG:4326) - synthetic |
| registered_bnf_hh | Registered beneficiary households (caseload) |
| target_sample_hh | Monitoring target = max(30, 8 % of registered) |
| access_level | Field-access difficulty: Easy / Moderate / Difficult |

## `data/raw/monitoring_records_raw.csv` (one row per monitoring visit, 45 columns)
| Column(s) | Description | Unit / values |
|---|---|---|
| record_id, hh_id | Visit id; household id (repeats on re-visits) | text |
| survey_date | Interview date (text in raw) | YYYY-MM-DD |
| enumerator_id | Data collector | E01-E10 |
| population_type, location_id, location_name, upazila | Where (raw text may be messy) | |
| intervention_type | Programme support received | text |
| latitude, longitude | Household GPS | decimal degrees, WGS84 |
| gps_accuracy_m | Horizontal accuracy reported by the device | metres |
| interview_duration_min | Interview length | minutes |
| respondent_sex, respondent_age, hh_head_sex | Respondent and head of household | |
| f_0_4 ... m_60plus (8 columns) | Household members by sex and age group (age segregation) | persons |
| hh_size_reported | Household size as typed | persons |
| ig_participant, ig_activity, ig_income_bdt | Income-generation participation, activity, monthly IGA income | Yes/No, text, BDT |
| monthly_income_bdt | Total monthly household income | BDT |
| market_distance_km, travel_time_min | Distance / time to nearest market | km, minutes |
| cultivated_area, area_unit | Cultivated area and its unit | decimal or acre |
| main_crop, crop_production_kg | Main crop and last-season production | text, kg |
| fcs_staples ... fcs_condiments (9 columns) | Days (0-7) each food group was eaten in the past 7 days | days |
| remarks | Free text | |

## Main derived columns (`data/processed/monitoring_households_latest_visit.csv`)
| Column | Meaning |
|---|---|
| visit_number, is_latest_visit | Panel-visit tracking; household analysis uses the latest |
| monitoring_round | R1 Jan-Apr, R2 May-Aug, R3 Sep-Dec |
| hh_size, hh_size_calc, age_sex_complete | Household size from the 8 age-sex cells; completeness flag |
| income_per_capita_bdt / _usd | Income / household size (USD at planning rate) |
| market_band | < 1, 1-3, 3-5, > 5 km |
| cultivated_area_decimal, cultivates, crop_yield_kg_per_decimal | Standardised area and yield |
| fcs, fcs_category | Food Consumption Score and Poor / Borderline / Acceptable |
| fcs_analysis_ok | Valid FCS and not straight-lined / rushed |
| gps_quality, km_from_location_centre, gps_usable | GPS QA outputs |
| flag_* | Individual QA flags (mismatch, speed, yield outlier, straight-line, short interview, GPS far, GPS duplicate) |
