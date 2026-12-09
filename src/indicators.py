"""Programme indicators used in donor reporting: FCS, beneficiary (BNF) counts, coverage."""
import numpy as np
import pandas as pd

from src import config as C


def compute_fcs(df):
    """WFP Food Consumption Score = sum(days eaten in last 7 days x food-group weight).
    Returns NaN when any of the nine food-group answers is missing (a partial score is biased)."""
    cols = list(C.FCS_WEIGHTS)
    score = sum(df[c] * w for c, w in C.FCS_WEIGHTS.items())
    return score.where(df[cols].notna().all(axis=1))


def fcs_category(score):
    """Poor <= 21 < Borderline <= 35 < Acceptable."""
    return pd.cut(score, [-np.inf, C.FCS_POOR_MAX, C.FCS_BORDERLINE_MAX, np.inf],
                  labels=["Poor", "Borderline", "Acceptable"])


def bnf_age_sex_table(hh, by=("population_type",)):
    """Sex- and age-disaggregated beneficiary (individual) counts.
    Only households with all 8 age-sex cells present are included; completeness is reported separately."""
    by = list(by)
    ok = hh[hh["age_sex_complete"]]
    rows = []
    for col, (sex, age) in C.AGE_SEX_COLS.items():
        g = ok.groupby(by)[col].sum().reset_index(name="individuals")
        g["sex"], g["age_group"] = sex, age
        rows.append(g)
    out = pd.concat(rows, ignore_index=True)
    out["age_group"] = pd.Categorical(out["age_group"], C.AGE_ORDER, ordered=True)
    return out.sort_values(by + ["age_group", "sex"]).reset_index(drop=True)


def bnf_summary(hh):
    """Headline beneficiary numbers by population type (unique households, not visits)."""
    g = hh.groupby("population_type")
    out = g.agg(households=("hh_id", "nunique"),
                individuals_disaggregated=("hh_size_calc", "sum"),
                complete_age_sex_hh=("age_sex_complete", "sum"),
                female_headed_hh=("hh_head_sex", lambda s: (s == "Female").sum()))
    out["age_sex_completeness"] = (out["complete_age_sex_hh"] / out["households"]).round(3)
    out["female_headed_share"] = (out["female_headed_hh"] / out["households"]).round(3)
    total = out.sum(numeric_only=True)
    total["age_sex_completeness"] = round(total["complete_age_sex_hh"] / total["households"], 3)
    total["female_headed_share"] = round(total["female_headed_hh"] / total["households"], 3)
    out.loc["Total"] = total
    return out.reset_index()


def coverage_status(ratio):
    if ratio < C.COVERAGE_CRITICAL:
        return "Critical gap"
    if ratio < C.COVERAGE_INSUFFICIENT:
        return "Insufficient"
    if ratio < C.COVERAGE_MET:
        return "Adequate"
    return "Target met"


def coverage_table(df_all, hh, ref):
    """Monitoring coverage per location, joined to the sampling frame so locations with ZERO
    records still appear (a records-only table would silently drop the worst gaps)."""
    agg = hh.groupby("location_id").agg(
        households_monitored=("hh_id", "nunique"),
        gps_usable_share=("gps_usable", "mean"),
        fcs_n=("fcs_analysis_ok", "sum"),
        individuals_reached=("hh_size", "sum"),
        median_fcs=("fcs", "median"))
    visits = df_all.groupby("location_id").agg(visits=("record_id", "count"),
                                               first_visit=("survey_date", "min"),
                                               last_visit=("survey_date", "max"),
                                               months_active=("survey_date", lambda s: s.dt.to_period("M").nunique()))
    out = ref.merge(agg, on="location_id", how="left").merge(visits, on="location_id", how="left")
    for c in ["households_monitored", "fcs_n", "visits", "months_active", "individuals_reached"]:
        out[c] = out[c].fillna(0).astype(int)
    out["gps_usable_share"] = out["gps_usable_share"].fillna(0)
    out["coverage_ratio"] = out["households_monitored"] / out["target_sample_hh"]
    out["coverage_status"] = out["coverage_ratio"].map(coverage_status)
    out["share_of_registered_monitored"] = out["households_monitored"] / out["registered_bnf_hh"]
    out["estimate_ok"] = out["fcs_n"] >= C.MIN_N_LOCATION_ESTIMATE
    out["data_sufficiency"] = np.where((out["coverage_ratio"] >= C.COVERAGE_INSUFFICIENT)
                                       & (out["gps_usable_share"] >= C.GPS_USABLE_MIN_SHARE),
                                       "Sufficient", "Insufficient")

    def reason(r):
        parts = []
        if r.households_monitored == 0:
            return "No monitoring records at all"
        if r.coverage_ratio < C.COVERAGE_INSUFFICIENT:
            parts.append(f"coverage {r.coverage_ratio:.0%} of target ({r.households_monitored}/{r.target_sample_hh} HH)")
        if r.gps_usable_share < C.GPS_USABLE_MIN_SHARE:
            parts.append(f"only {r.gps_usable_share:.0%} usable GPS")
        if not r.estimate_ok:
            parts.append(f"n={r.fcs_n} valid FCS (<{C.MIN_N_LOCATION_ESTIMATE}): no location-level estimate")
        return "; ".join(parts) if parts else "meets coverage and GPS rules"

    out["reason"] = out.apply(reason, axis=1)
    return out
