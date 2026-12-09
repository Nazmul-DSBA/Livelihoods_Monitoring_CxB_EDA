"""Cleaning + quality-assurance flags for household monitoring records.

Principles
  * never edit raw data; every change is logged (what / why / how many rows)
  * fix only what can be fixed with certainty (unit, sign, swapped columns, reference lookups)
  * otherwise set to missing and FLAG - never invent values
  * GPS is not imputed: unusable points are excluded from maps, location totals use the reference table
"""
import numpy as np
import pandas as pd

from src import config as C
from src.decision_log import DecisionLog
from src.geo import haversine_km, in_bbox
from src.indicators import compute_fcs, fcs_category


def load_raw():
    """Read raw files. keep_default_na=False so the word 'None' (a real category) is not read as missing."""
    rec = pd.read_csv(C.RAW_RECORDS, keep_default_na=False, na_values=[""])
    ref = pd.read_csv(C.LOCATION_REF)
    return rec, ref


def _canon_population(v):
    v = str(v).strip().lower()
    return "Rohingya Camp" if "camp" in v else ("Host Community" if "host" in v else np.nan)


def clean_records(raw, ref, log=None):
    log = log or DecisionLog()
    df = raw.copy()

    # ---- 1. duplicates --------------------------------------------------------------------------
    n = int(df.duplicated().sum())
    df = df.drop_duplicates().reset_index(drop=True)
    log.add("1 Duplicates", "Exact duplicate submissions (form sent twice)", "Dropped, kept first",
            "Double counting inflates beneficiaries and coverage", n)
    n = int(df.duplicated("record_id").sum())
    df = df.drop_duplicates("record_id", keep="last").reset_index(drop=True)
    log.add("1 Duplicates", "Repeated record_id with different content", "Kept last", "record_id must be unique", n)

    # ---- 2. location / population from the reference table ------------------------------------------
    unknown = ~df["location_id"].isin(ref["location_id"])
    log.add("2 Reference", "location_id not in sampling frame", "None found" if unknown.sum() == 0 else "Flagged",
            "location_id is the join key to targets and GIS", int(unknown.sum()))
    typed = df["population_type"].map(_canon_population)
    merged = df[["location_id"]].merge(ref[["location_id", "population_type"]], on="location_id", how="left")
    mismatch = int((typed.to_numpy() != merged["population_type"].to_numpy()).sum())
    n_variants = int(raw["population_type"].nunique())
    df = df.drop(columns=["population_type", "location_name", "upazila"]).merge(
        ref[["location_id", "location_name", "population_type", "upazila", "access_level"]],
        on="location_id", how="left")
    log.add("2 Reference", f"population_type typed {n_variants} different ways; location names with spaces/caps",
            "Replaced with canonical values from location_reference via location_id",
            f"Reference table is authoritative; {mismatch} records disagreed with it after text normalising", len(df))

    for col in ["enumerator_id", "respondent_sex", "hh_head_sex", "ig_participant", "ig_activity",
                "intervention_type", "main_crop", "area_unit"]:
        df[col] = df[col].astype("string").str.strip()
    df["respondent_sex"] = df["respondent_sex"].str.upper().str[0].map({"F": "Female", "M": "Male"})
    df["area_unit"] = df["area_unit"].str.lower()

    # ---- 3. dates ------------------------------------------------------------------------------------------
    d = pd.to_datetime(df["survey_date"], format="%Y-%m-%d", errors="coerce")
    bad = d.isna() | (d < pd.Timestamp(C.PERIOD_START)) | (d > pd.Timestamp(C.PERIOD_END))
    df["survey_date"] = d.mask(bad)
    df["date_invalid"] = bad
    log.add("3 Dates", f"survey_date outside reporting window {C.PERIOD_START} to {C.PERIOD_END}",
            "Set date to missing, kept the record (flag date_invalid)",
            "Future/pre-programme dates are typing errors; household still counts for coverage", int(bad.sum()))
    m = df["survey_date"].dt.month
    df["monitoring_round"] = np.select([m <= 4, m <= 8, m >= 9], ["R1 (Jan-Apr)", "R2 (May-Aug)", "R3 (Sep-Dec)"],
                                       default="Unknown")
    df = df.sort_values(["hh_id", "survey_date"]).reset_index(drop=True)
    df["visit_number"] = df.groupby("hh_id").cumcount() + 1
    df["is_latest_visit"] = ~df.duplicated("hh_id", keep="last")
    log.add("3 Dates", "Households visited more than once (panel visits)",
            "Added visit_number and is_latest_visit; household-level analysis uses the latest visit",
            "Counting visits as households would overstate beneficiaries and pseudo-replicate FCS",
            int((~df["is_latest_visit"]).sum()))

    # ---- 4. age / sex disaggregation (BNF counting) ----------------------------------------------------------------
    age_cols = list(C.AGE_SEX_COLS)
    neg = (df[age_cols] < 0).sum().sum()
    df[age_cols] = df[age_cols].mask(df[age_cols] < 0)
    log.add("4 BNF / age-sex", "Negative member counts", "Set to missing", "A count cannot be negative", int(neg))
    df["hh_size_calc"] = df[age_cols].sum(axis=1, min_count=len(age_cols))
    df["age_sex_complete"] = df["hh_size_calc"].notna()
    mism = df["age_sex_complete"] & (df["hh_size_reported"] != df["hh_size_calc"])
    df["hh_size"] = df["hh_size_calc"].fillna(df["hh_size_reported"])
    df.loc[(df["hh_size"] < 1) | (df["hh_size"] > C.HH_SIZE_MAX), "hh_size"] = np.nan
    df["flag_hh_size_mismatch"] = mism
    log.add("4 BNF / age-sex", "Reported household size differs from sum of age-sex groups",
            "Used the sum of the 8 age-sex cells; kept flag_hh_size_mismatch",
            "Disaggregated cells are what donors audit; the total must equal them", int(mism.sum()))
    log.add("4 BNF / age-sex", "Household with a missing age-sex cell", "Kept for HH counts; excluded from age-sex tables",
            "Cannot place all members in an age/sex group without guessing", int((~df["age_sex_complete"]).sum()))

    # ---- 5. income generation ------------------------------------------------------------------------------------------
    inc = df["monthly_income_bdt"]
    neg_inc = inc < 0
    big_inc = inc > C.INCOME_MAX_BDT
    df.loc[neg_inc | big_inc, "monthly_income_bdt"] = np.nan
    log.add("5 Income", "Negative income", "Set to missing", "Impossible value", int(neg_inc.sum()))
    log.add("5 Income", f"Monthly income > {C.INCOME_MAX_BDT:,} BDT (annual typed as monthly?)", "Set to missing",
            "Implausible for target households; true value unknown", int(big_inc.sum()))
    df["income_per_capita_bdt"] = (df["monthly_income_bdt"] / df["hh_size"]).round(0)
    df["income_per_capita_usd"] = (df["income_per_capita_bdt"] / C.BDT_PER_USD).round(2)
    df["ig_participant_bool"] = df["ig_participant"].eq("Yes")

    # ---- 6. market access ----------------------------------------------------------------------------------------------------
    dist = df["market_distance_km"]
    metres = dist >= 100
    df.loc[metres, "market_distance_km"] = dist[metres] / 1000
    log.add("6 Market", "Distance >= 100 'km' (metres typed in km field)", "Divided by 1000",
            "Result is a plausible 0.4-4.5 km; unit slip is certain", int(metres.sum()))
    impossible = df["market_distance_km"] > C.MARKET_KM_MAX
    df.loc[impossible, "market_distance_km"] = np.nan
    log.add("6 Market", f"Distance between {C.MARKET_KM_MAX} and 100 km", "Set to missing",
            "Not credible for a village/camp market trip; cannot be corrected", int(impossible.sum()))
    speed = df["market_distance_km"] / (df["travel_time_min"] / 60)
    df["flag_travel_speed"] = (speed > 25) | (speed < 1)
    log.add("6 Market", "Travel time inconsistent with distance (implied speed <1 or >25 km/h)",
            "Kept, flagged flag_travel_speed", "Possible entry error in either field; verify with enumerator",
            int(df["flag_travel_speed"].sum()))
    df["market_band"] = pd.cut(df["market_distance_km"], [-0.01, 1, 3, 5, np.inf],
                               labels=["< 1 km", "1-3 km", "3-5 km", "> 5 km"])

    # ---- 7. cultivated area and crop yield ---------------------------------------------------------------------------------------------
    acre = df["area_unit"].eq("acre")
    df.loc[acre, "cultivated_area"] = df.loc[acre, "cultivated_area"] * C.ACRE_TO_DECIMAL
    df["cultivated_area_decimal"] = df["cultivated_area"]
    log.add("7 Cultivation", "Area recorded in acres", "Converted to decimal (1 acre = 100 decimal)",
            "One unit is needed for totals and yield", int(acre.sum()))
    huge = df["cultivated_area_decimal"] > C.CULTIVATED_MAX_DECIMAL
    df.loc[huge, "cultivated_area_decimal"] = np.nan
    log.add("7 Cultivation", f"Cultivated area > {C.CULTIVATED_MAX_DECIMAL} decimal (2.5 acres)", "Set to missing",
            "Not a smallholder plot; probably square metres or a typo", int(huge.sum()))
    df["cultivates"] = df["cultivated_area_decimal"] > 0
    df["crop_yield_kg_per_decimal"] = np.where(
        df["cultivates"] & (df["crop_production_kg"] > 0),
        df["crop_production_kg"] / df["cultivated_area_decimal"], np.nan)
    key = df["main_crop"].fillna("None") + "|" + df["population_type"]
    med = df.groupby(key)["crop_yield_kg_per_decimal"].transform("median")
    mad = df.groupby(key)["crop_yield_kg_per_decimal"].transform(lambda s: (s - s.median()).abs().median())
    robust_z = 0.6745 * (df["crop_yield_kg_per_decimal"] - med) / mad.replace(0, np.nan)
    df["flag_yield_outlier"] = robust_z.abs() > 3.5
    log.add("7 Cultivation", "Yield (kg/decimal) far from the typical yield of the same crop and population",
            "Kept, flagged flag_yield_outlier (modified z-score > 3.5); excluded from yield summaries",
            "Could be a real bumper crop or an extra zero in production - needs field verification",
            int(df["flag_yield_outlier"].sum()))

    # ---- 8. food consumption score -------------------------------------------------------------------------------------------------------
    fcols = list(C.FCS_WEIGHTS)
    invalid = ((df[fcols] < 0) | (df[fcols] > 7)).sum().sum()
    df[fcols] = df[fcols].mask((df[fcols] < 0) | (df[fcols] > 7))
    log.add("8 FCS", "Food-group days outside 0-7", "Set to missing", "A 7-day recall cannot exceed 7 days", int(invalid))
    df["fcs"] = compute_fcs(df)
    df["fcs_category"] = fcs_category(df["fcs"])
    log.add("8 FCS", "FCS cannot be computed when any of the 9 food groups is missing", "FCS left missing",
            "A partial score would be biased low", int(df["fcs"].isna().sum()))
    df["flag_fcs_straightline"] = df[fcols].nunique(axis=1).eq(1) & df[fcols].notna().all(axis=1)
    df["flag_short_interview"] = df["interview_duration_min"] < C.SHORT_INTERVIEW_MIN
    df["fcs_analysis_ok"] = df["fcs"].notna() & ~df["flag_fcs_straightline"] & ~df["flag_short_interview"]
    log.add("8 FCS", "Straight-lining (same answer for all 9 food groups) or interview < "
            f"{C.SHORT_INTERVIEW_MIN} min", "Flagged; excluded from FCS analysis (fcs_analysis_ok = False)",
            "Typical sign of unreliable enumeration; escalate to field supervisor",
            int((df["flag_fcs_straightline"] | df["flag_short_interview"]).sum()))

    # ---- 9. GPS quality ----------------------------------------------------------------------------------------------------------------------
    df = _clean_gps(df, ref, log)

    df["qa_flag_count"] = df[["date_invalid", "flag_hh_size_mismatch", "flag_travel_speed", "flag_yield_outlier",
                              "flag_fcs_straightline", "flag_short_interview", "flag_gps_far",
                              "flag_gps_duplicate"]].sum(axis=1)
    return df, log


def _clean_gps(df, ref, log):
    lat, lon = df["latitude"], df["longitude"]

    swapped = lat.between(C.BBOX["lon_min"], C.BBOX["lon_max"]) & lon.between(C.BBOX["lat_min"], C.BBOX["lat_max"])
    df.loc[swapped, ["latitude", "longitude"]] = df.loc[swapped, ["longitude", "latitude"]].to_numpy()
    log.add("9 GPS", "Latitude and longitude swapped", "Swapped back", "Values only fit the district if swapped",
            int(swapped.sum()))

    neg = df["longitude"] < 0
    df.loc[neg, "longitude"] = df.loc[neg, "longitude"].abs()
    log.add("9 GPS", "Negative longitude (Bangladesh is east)", "Sign corrected", "Only the sign is wrong", int(neg.sum()))

    both = df["latitude"].notna() & df["longitude"].notna()
    outside = both & ~in_bbox(df["latitude"], df["longitude"])
    df.loc[outside, ["latitude", "longitude"]] = np.nan
    log.add("9 GPS", "Coordinates outside Cox's Bazar district (0,0 placeholder, dropped digit)",
            "Set to missing - NOT imputed", "We never invent a household location", int(outside.sum()))

    df["gps_present"] = df["latitude"].notna() & df["longitude"].notna()
    log.add("9 GPS", "Missing coordinates", "Left missing (record kept)",
            "Household still counts for coverage; it is excluded from point maps", int((~df["gps_present"]).sum()))

    acc = df["gps_accuracy_m"].mask(df["gps_accuracy_m"] >= C.GPS_SENTINEL_M)
    log.add("9 GPS", "gps_accuracy_m = 999 (device default, not a measurement)", "Set to missing",
            "Would be read as 'very poor accuracy' and distort statistics", int((df["gps_accuracy_m"] >= C.GPS_SENTINEL_M).sum()))
    df["gps_accuracy_m"] = acc
    df["gps_quality"] = pd.cut(acc, [-np.inf, C.GPS_GOOD_M, C.GPS_ACCEPTABLE_M, C.GPS_MAX_M, np.inf],
                               labels=["Good (<=10 m)", "Acceptable (10-30 m)", "Poor (30-50 m)", "Unusable (>50 m)"])
    df["gps_quality"] = df["gps_quality"].astype(object).where(acc.notna(), "Unknown")

    cent = ref.set_index("location_id")[["centroid_lat", "centroid_lon"]]
    c_lat = df["location_id"].map(cent["centroid_lat"])
    c_lon = df["location_id"].map(cent["centroid_lon"])
    df["km_from_location_centre"] = haversine_km(df["latitude"], df["longitude"], c_lat, c_lon).round(2)
    df["flag_gps_far"] = df["gps_present"] & (df["km_from_location_centre"] > C.MAX_KM_FROM_LOCATION_CENTRE)
    log.add("9 GPS", f"Point > {C.MAX_KM_FROM_LOCATION_CENTRE:g} km from the centre of its recorded location",
            "Flagged (flag_gps_far); excluded from maps", "Household is probably recorded under the wrong location or the GPS is wrong",
            int(df["flag_gps_far"].sum()))

    key = df["latitude"].round(6).astype(str) + "," + df["longitude"].round(6).astype(str)
    sub = df[df["gps_present"]]
    cnt = sub.groupby([sub["enumerator_id"].astype(str), key[sub.index]])["hh_id"].transform("nunique")
    df["flag_gps_duplicate"] = False
    df.loc[cnt.index, "flag_gps_duplicate"] = cnt >= C.GPS_DUPLICATE_MIN_HH
    log.add("9 GPS", f"Same enumerator, identical coordinates for >= {C.GPS_DUPLICATE_MIN_HH} households",
            "Flagged (flag_gps_duplicate); excluded from maps", "Typical copy-paste of one location; households were not visited where recorded",
            int(df["flag_gps_duplicate"].sum()))

    df["gps_usable"] = (df["gps_present"] & ~df["flag_gps_far"] & ~df["flag_gps_duplicate"]
                        & (df["gps_quality"] != "Unusable (>50 m)"))
    log.add("9 GPS", "Combined mapping rule", "gps_usable = valid + near location + not duplicated + accuracy <= 50 m (or unknown)",
            "Only these points go to QGIS / Power BI point layers", int(df["gps_usable"].sum()))
    return df


def latest_per_household(df):
    """One row per household (latest visit) - the unit for beneficiary counts and indicator analysis."""
    return df[df["is_latest_visit"]].copy()
