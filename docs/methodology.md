# Methodology and reporting rules

All thresholds live in [`src/config.py`](../src/config.py). Change a number there and re-run the pipeline to see its effect.

## 1. Unit of analysis
| Level | Definition | Used for |
|---|---|---|
| Visit (record) | One monitoring interview (`record_id`) | data quality, enumerator checks, timeline |
| Household | One `hh_id`, **latest visit** | beneficiary (BNF) counts, coverage, FCS, market-access analysis |
| Location | `location_id` (camp or host-community union) | coverage vs target, maps |

Some households are visited twice. Counting visits as households would overstate beneficiaries and pseudo-replicate food-security results, so every household-level number uses the latest visit only.

## 2. Indicators
**Beneficiary (BNF) counting** - unique households per location and population group; individuals are the sum of eight sex x age cells (0-4, 5-17, 18-59, 60+). Households with any missing cell are counted as households but excluded from the age-sex tables; the share with complete disaggregation is reported.

**Food Consumption Score (FCS)** - WFP 7-day recall: days eaten (0-7) for 9 food groups x weight (staples 2, pulses 3, vegetables 1, fruit 1, meat/fish/eggs 4, dairy 4, sugar 0.5, oil 0.5, condiments 0). Range 0-112. Categories: Poor <= 21, Borderline 21.5-35, Acceptable > 35. Some country offices use 28/42 where oil and sugar are eaten daily - confirm the agreed cut-offs before donor submission. A score is not computed if any food group is missing.

**Income generation** - monthly household income (BDT), income per capita (income / household size), USD at the planning rate in `config.py`, and participation in a supported income-generating activity (IGA).

**Market access** - self-reported distance (km) and travel time to the nearest market; analysis bands < 1, 1-3, 3-5, > 5 km.

**Cultivated area and yield** - area converted to *decimal* (1 acre = 100 decimal); yield = production kg / area. Yields are compared like-for-like (vegetables only for camp vs host) because crops differ.

**Coverage** = unique households monitored / target sample. Target sample per location = max(30, 8 % of registered beneficiary households). Status: **Critical gap** < 40 %, **Insufficient** 40-69 %, **Adequate** 70-99 %, **Target met** >= 100 %.

**Representation index** = share of monitored households / share of registered households. 1.0 = proportional; < 1 under-represented.

**Insufficient monitoring data** (a location is flagged if either rule fails):
1. coverage < 70 % of target, **or**
2. < 80 % of its households have usable GPS.

Separately, a location with fewer than 30 valid FCS records gets no location-level estimate (`estimate_ok = False`).

Coverage is computed from the **sampling frame** (`location_reference.csv`) joined to the records, so a location with zero records still appears. A records-only table silently drops the worst gaps.

## 3. Cleaning policy
1. Never edit raw data; all changes are in code and logged (`reports/decision_log.csv`).
2. **Correct** only when the fix is certain: unit slips (acre -> decimal, metres -> km), sign errors, swapped latitude/longitude, canonical names from the reference table.
3. **Set to missing + flag** when the true value is unknowable (impossible incomes, 0,0 coordinates, FCS days > 7).
4. **Keep + flag** when a value might be real (yield outliers, travel-speed oddities).
5. **Never impute** GPS, FCS, income or yield. Missing means missing; analyses state their n.
6. Records are excluded from FCS analysis if straight-lined (same answer for all 9 food groups) or the interview took < 10 minutes.

## 4. GPS quality rules
| Rule | Threshold | Treatment |
|---|---|---|
| Swapped lat/lon | values fit district only if swapped | swap back |
| Negative longitude | sign error | make positive |
| Outside Cox's Bazar box (0,0, dropped digit) | lat 20.5-21.6, lon 91.9-92.5 | set missing |
| Sentinel accuracy | >= 500 m (999) | set missing |
| Accuracy class | Good <= 10 m, Acceptable <= 30, Poor <= 50, Unusable > 50 | `gps_quality` |
| Far from own location | > 3 km from the location centre | flag, exclude from maps |
| Copy-pasted GPS | same enumerator + identical coordinates, >= 3 households | flag, exclude from maps |

`gps_usable` = valid + near location + not duplicated + accuracy <= 50 m (or unknown). Only usable points go to `gis/`.

## 5. Statistics
* **Spearman rank correlation** for distance vs FCS (FCS is bounded and not normal).
* **Mann-Whitney U** (continuous) and **chi-square** (categories) for camp vs host comparisons - descriptive, not causal.
* **OLS regression** (NumPy) of FCS on distance in three nested models: distance only; + camp indicator; + log income per capita, IGA participation, cultivation. The change in the distance coefficient between M1 and M2/M3 demonstrates **confounding**: camps are closer to markets but poorer, which masks the distance effect when groups are pooled.

## 6. Limits
Cross-sectional monitoring data; target-based (not random) sampling; self-reported distance and income; synthetic data. Findings describe monitored households and are associations, not impact estimates.
