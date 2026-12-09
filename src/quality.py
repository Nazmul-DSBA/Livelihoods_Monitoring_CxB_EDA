"""Data-quality summaries: visit-level flag counts and enumerator checks."""
import pandas as pd


def data_quality_table(df):
    n = len(df)
    items = {
        "Invalid survey date": df["date_invalid"].sum(),
        "Household size differs from age-sex sum": df["flag_hh_size_mismatch"].sum(),
        "Travel time inconsistent with distance": df["flag_travel_speed"].sum(),
        "Crop yield outlier": df["flag_yield_outlier"].sum(),
        "FCS straight-lining": df["flag_fcs_straightline"].sum(),
        "Interview shorter than 10 min": df["flag_short_interview"].sum(),
        "No usable GPS coordinates": (~df["gps_present"]).sum(),
        "GPS far from recorded location": df["flag_gps_far"].sum(),
        "Copy-pasted GPS": df["flag_gps_duplicate"].sum(),
        "GPS accuracy > 50 m": (df["gps_quality"] == "Unusable (>50 m)").sum(),
        "Not usable for mapping (any GPS reason)": (~df["gps_usable"]).sum(),
    }
    out = pd.DataFrame({"check": list(items), "visits_flagged": [int(v) for v in items.values()]})
    out["share_of_visits"] = (out["visits_flagged"] / n).round(3)
    return out


def enumerator_table(df):
    g = df.groupby("enumerator_id")
    out = g.agg(visits=("record_id", "count"),
                straightline_or_short=("fcs_analysis_ok", lambda s: int((~s).sum())),
                median_interview_min=("interview_duration_min", "median"),
                gps_unusable=("gps_usable", lambda s: int((~s).sum())))
    out["flag_rate"] = (out["straightline_or_short"] / out["visits"]).round(3)
    return out.reset_index().sort_values("flag_rate", ascending=False)
