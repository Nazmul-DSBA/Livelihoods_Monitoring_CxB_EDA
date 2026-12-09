"""Analysis functions for the six donor-reporting questions. Each returns tidy DataFrames."""
import numpy as np
import pandas as pd
from scipy import stats

from src import config as C
from src.geo import haversine_km


# ---------------------------------------------------------------------------------------------
# Q3  Geographical distribution of monitoring records
# ---------------------------------------------------------------------------------------------
def geographic_distribution(cov, pts):
    loc = cov[["location_id", "location_name", "population_type", "upazila", "registered_bnf_hh",
               "target_sample_hh", "households_monitored"]].copy()
    loc["share_of_monitoring"] = loc["households_monitored"] / loc["households_monitored"].sum()
    loc["share_of_registered"] = loc["registered_bnf_hh"] / loc["registered_bnf_hh"].sum()
    # 1.0 = monitored in proportion to caseload; >1 over-represented; <1 under-represented
    loc["representation_index"] = (loc["share_of_monitoring"] / loc["share_of_registered"]).round(2)
    upz = loc.groupby(["upazila", "population_type"], as_index=False).agg(
        locations=("location_id", "count"), registered_bnf_hh=("registered_bnf_hh", "sum"),
        target_sample_hh=("target_sample_hh", "sum"), households_monitored=("households_monitored", "sum"))
    upz["coverage_ratio"] = (upz["households_monitored"] / upz["target_sample_hh"]).round(3)
    upz["share_of_monitoring"] = (upz["households_monitored"] / upz["households_monitored"].sum()).round(3)
    upz["share_of_registered"] = (upz["registered_bnf_hh"] / upz["registered_bnf_hh"].sum()).round(3)

    ref_w = cov["registered_bnf_hh"]
    reg_lat = np.average(cov["centroid_lat"], weights=ref_w)
    reg_lon = np.average(cov["centroid_lon"], weights=ref_w)
    mon_lat, mon_lon = pts["latitude"].mean(), pts["longitude"].mean()
    shift_km = float(haversine_km(reg_lat, reg_lon, mon_lat, mon_lon))
    direction = "north" if mon_lat > reg_lat else "south"
    centre = {"registered_centre": (round(reg_lat, 4), round(reg_lon, 4)),
              "monitoring_centre": (round(mon_lat, 4), round(mon_lon, 4)),
              "shift_km": round(shift_km, 1), "direction": direction}
    top = loc.sort_values("households_monitored", ascending=False)
    centre["top3_share"] = round(float(top["share_of_monitoring"].head(3).sum()), 3)
    return loc.sort_values("representation_index", ascending=False), upz, centre


# ---------------------------------------------------------------------------------------------
# Q4  Camp vs host community
# ---------------------------------------------------------------------------------------------
def coverage_by_population(cov):
    g = cov.groupby("population_type")
    out = g.agg(locations=("location_id", "count"), registered_bnf_hh=("registered_bnf_hh", "sum"),
                target_sample_hh=("target_sample_hh", "sum"), households_monitored=("households_monitored", "sum"),
                visits=("visits", "sum"), locations_no_data=("households_monitored", lambda s: int((s == 0).sum())),
                locations_insufficient=("data_sufficiency", lambda s: int((s == "Insufficient").sum())),
                locations_estimate_ok=("estimate_ok", "sum"))
    out["coverage_ratio"] = (out["households_monitored"] / out["target_sample_hh"]).round(3)
    out["monitored_per_100_registered"] = (100 * out["households_monitored"] / out["registered_bnf_hh"]).round(2)
    out["gps_usable_share_wtd"] = g.apply(
        lambda d: np.average(d["gps_usable_share"], weights=d["households_monitored"].clip(lower=1)),
        include_groups=False).round(3)
    st = cov.pivot_table(index="population_type", columns="coverage_status", values="location_id",
                         aggfunc="count", fill_value=0)
    for c in C.STATUS_COLORS:
        out[c] = st[c] if c in st else 0
    return out.reset_index()


def indicator_comparison(hh):
    """Camp vs host: key programme indicators with a significance test (descriptive, not causal)."""
    camp = hh[hh["population_type"] == "Rohingya Camp"]
    host = hh[hh["population_type"] == "Host Community"]
    ok_c, ok_h = camp[camp["fcs_analysis_ok"]], host[host["fcs_analysis_ok"]]
    cult_c, cult_h = camp[camp["cultivates"]], host[host["cultivates"]]
    # like-for-like: vegetables only (camp gardens are all vegetables; host plots are mostly rice)
    yld = lambda d: d.loc[~d["flag_yield_outlier"] & d["main_crop"].eq("Vegetables"), "crop_yield_kg_per_decimal"]

    def cont(label, a, b, fmt="{:.1f}", stat="median"):
        a, b = a.dropna(), b.dropna()
        fa, fb = (a.median(), b.median()) if stat == "median" else (a.mean(), b.mean())
        p = stats.mannwhitneyu(a, b).pvalue if len(a) > 5 and len(b) > 5 else np.nan
        return {"indicator": f"{label} ({stat})", "Rohingya Camp": fmt.format(fa), "Host Community": fmt.format(fb),
                "n_camp": len(a), "n_host": len(b), "p_value": p}

    def share(label, a, b):
        p = stats.chi2_contingency(pd.crosstab(np.r_[np.zeros(len(a)), np.ones(len(b))],
                                               np.r_[a.to_numpy(), b.to_numpy()]))[1]
        return {"indicator": label, "Rohingya Camp": f"{a.mean():.0%}", "Host Community": f"{b.mean():.0%}",
                "n_camp": len(a), "n_host": len(b), "p_value": p}

    rows = [
        cont("FCS score", ok_c["fcs"], ok_h["fcs"], stat="mean"),
        share("FCS Poor (<=21)", ok_c["fcs_category"].eq("Poor"), ok_h["fcs_category"].eq("Poor")),
        share("FCS Poor or Borderline (<=35)", ok_c["fcs_category"].isin(["Poor", "Borderline"]),
              ok_h["fcs_category"].isin(["Poor", "Borderline"])),
        cont("Income per capita, USD/month", camp["income_per_capita_usd"], host["income_per_capita_usd"], "{:.1f}"),
        share("Households in income-generation (IGA)", camp["ig_participant_bool"], host["ig_participant_bool"]),
        cont("Market distance, km", camp["market_distance_km"], host["market_distance_km"], "{:.1f}"),
        share("Households cultivating", camp["cultivates"], host["cultivates"]),
        cont("Cultivated area of cultivators, decimal", cult_c["cultivated_area_decimal"],
             cult_h["cultivated_area_decimal"], "{:.1f}"),
        cont("Vegetable yield, kg per decimal", yld(cult_c), yld(cult_h), "{:.1f}"),
        cont("Household size", camp["hh_size"], host["hh_size"], "{:.1f}"),
        share("Female-headed households", camp["hh_head_sex"].eq("Female"), host["hh_head_sex"].eq("Female")),
        cont("GPS accuracy, m", camp["gps_accuracy_m"], host["gps_accuracy_m"], "{:.1f}"),
    ]
    out = pd.DataFrame(rows)
    out["p_value"] = out["p_value"].map(lambda p: "<0.001" if p < 0.001 else f"{p:.3f}")
    return out


# ---------------------------------------------------------------------------------------------
# Q5  Locations with insufficient monitoring data
# ---------------------------------------------------------------------------------------------
def insufficient_locations(cov):
    cols = ["location_id", "location_name", "population_type", "upazila", "access_level", "registered_bnf_hh",
            "target_sample_hh", "households_monitored", "coverage_ratio", "coverage_status", "gps_usable_share",
            "fcs_n", "estimate_ok", "reason"]
    out = cov[cov["data_sufficiency"] == "Insufficient"][cols].copy()
    out["additional_hh_needed"] = (np.ceil(C.COVERAGE_INSUFFICIENT * out["target_sample_hh"])
                                   - out["households_monitored"]).clip(lower=0).astype(int)
    out["additional_hh_to_target"] = (out["target_sample_hh"] - out["households_monitored"]).clip(lower=0).astype(int)
    return out.sort_values("coverage_ratio").reset_index(drop=True)


# ---------------------------------------------------------------------------------------------
# Q6  Market access vs food security
# ---------------------------------------------------------------------------------------------
def ols(y, X, names):
    X1 = np.column_stack([np.ones(len(y)), X])
    beta, *_ = np.linalg.lstsq(X1, y, rcond=None)
    resid = y - X1 @ beta
    dof = len(y) - X1.shape[1]
    s2 = resid @ resid / dof
    se = np.sqrt(np.diag(s2 * np.linalg.inv(X1.T @ X1)))
    t = beta / se
    p = 2 * (1 - stats.t.cdf(np.abs(t), dof))
    r2 = 1 - (resid @ resid) / ((y - y.mean()) @ (y - y.mean()))
    return pd.DataFrame({"term": ["Intercept"] + names, "coef": beta, "se": se, "p_value": p}), r2, len(y)


def market_access_analysis(hh):
    d = hh[hh["fcs_analysis_ok"] & hh["market_distance_km"].notna()].copy()
    rows = []
    for label, sub in [("All households", d), ("Rohingya Camp", d[d["population_type"] == "Rohingya Camp"]),
                       ("Host Community", d[d["population_type"] == "Host Community"])]:
        rho, p = stats.spearmanr(sub["market_distance_km"], sub["fcs"])
        rows.append({"group": label, "n": len(sub), "spearman_rho": round(rho, 3), "p_value": p})
    corr = pd.DataFrame(rows)

    band = (d.groupby(["population_type", "market_band"], observed=True)
            .agg(n=("fcs", "size"), mean_fcs=("fcs", "mean"),
                 pct_poor=("fcs_category", lambda s: (s == "Poor").mean()),
                 pct_poor_or_borderline=("fcs_category", lambda s: s.isin(["Poor", "Borderline"]).mean()))
            .round(3).reset_index())
    band_all = (d.groupby("market_band", observed=True)
                .agg(n=("fcs", "size"), mean_fcs=("fcs", "mean"),
                     pct_poor_or_borderline=("fcs_category", lambda s: s.isin(["Poor", "Borderline"]).mean()))
                .round(3).reset_index())

    m = d.dropna(subset=["income_per_capita_bdt"]).copy()
    m = m[m["income_per_capita_bdt"] > 0]
    y = m["fcs"].to_numpy()
    camp = (m["population_type"] == "Rohingya Camp").astype(float).to_numpy()
    dist = m["market_distance_km"].to_numpy()
    loginc = np.log(m["income_per_capita_bdt"]).to_numpy()
    ig = m["ig_participant_bool"].astype(float).to_numpy()
    cult = m["cultivates"].astype(float).to_numpy()
    specs = [("M1: distance only", np.column_stack([dist]), ["market_distance_km"]),
             ("M2: + camp indicator", np.column_stack([dist, camp]), ["market_distance_km", "camp"]),
             ("M3: + income, IGA, cultivation", np.column_stack([dist, camp, loginc, ig, cult]),
              ["market_distance_km", "camp", "log_income_per_capita", "ig_participant", "cultivates"])]
    models = []
    for name, X, names in specs:
        res, r2, n = ols(y, X, names)
        res.insert(0, "model", name)
        res["n"], res["r2"] = n, round(r2, 3)
        models.append(res)
    models = pd.concat(models, ignore_index=True)
    return d, corr, band, band_all, models
