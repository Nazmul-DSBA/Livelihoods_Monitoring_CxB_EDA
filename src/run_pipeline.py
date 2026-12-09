"""End-to-end pipeline:  raw data -> clean -> indicators -> six analyses -> figures, tables, GIS layers, brief.

Usage
    python -m src.run_pipeline                 # uses data/raw if present, else generates it
    python -m src.run_pipeline --regenerate    # rebuild the synthetic raw data first
"""
import argparse

import matplotlib

matplotlib.use("Agg")  # headless: write PNG files, never open windows

import pandas as pd  # noqa: E402

from src import analysis as A  # noqa: E402
from src import config as C  # noqa: E402
from src import geo, plots  # noqa: E402
from src.clean import clean_records, latest_per_household, load_raw  # noqa: E402
from src.decision_log import DecisionLog  # noqa: E402
from src.generate_synthetic_data import generate  # noqa: E402
from src.indicators import bnf_age_sex_table, bnf_summary, coverage_table  # noqa: E402
from src.quality import data_quality_table, enumerator_table  # noqa: E402


def md_table(df, floatfmt="{:.2f}"):
    """Minimal DataFrame -> Markdown table (no extra dependency)."""
    cols = list(df.columns)
    out = ["| " + " | ".join(map(str, cols)) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for row in df.itertuples(index=False):
        cells = [floatfmt.format(v) if isinstance(v, float) else str(v) for v in row]
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


def run(regenerate=False):
    for d in (C.DATA_INTERIM, C.DATA_PROCESSED, C.TABLES, C.MAPS, C.FIGURES, C.GIS):
        d.mkdir(parents=True, exist_ok=True)
    if regenerate or not C.RAW_RECORDS.exists():
        generate()

    # ---- clean --------------------------------------------------------------------------------------
    raw, ref = load_raw()
    log = DecisionLog()
    df, log = clean_records(raw, ref, log)
    hh = latest_per_household(df)
    df.to_csv(C.DATA_INTERIM / "monitoring_clean_all_visits.csv", index=False)
    hh.to_csv(C.DATA_PROCESSED / "monitoring_households_latest_visit.csv", index=False)

    # ---- indicators -----------------------------------------------------------------------------------
    cov = coverage_table(df, hh, ref)
    bnf = bnf_summary(hh)
    bnf_pop = bnf_age_sex_table(hh, ["population_type"])
    bnf_loc = bnf_age_sex_table(hh, ["location_id", "location_name", "population_type"])

    # ---- six analyses ------------------------------------------------------------------------------------
    pts = hh[hh["gps_usable"]]
    geo_loc, geo_upz, centre = A.geographic_distribution(cov, pts)
    cov_pop = A.coverage_by_population(cov)
    comp = A.indicator_comparison(hh)
    insuff = A.insufficient_locations(cov)
    d_mkt, corr, band, band_all, models = A.market_access_analysis(hh)
    dq, enum = data_quality_table(df), enumerator_table(df)

    tables = {"bnf_summary": bnf, "bnf_age_sex_by_population": bnf_pop, "bnf_age_sex_by_location": bnf_loc,
              "coverage_by_location": cov, "coverage_by_population": cov_pop, "geographic_by_location": geo_loc,
              "geographic_by_upazila": geo_upz, "camp_vs_host_indicators": comp, "insufficient_locations": insuff,
              "market_access_correlations": corr, "market_access_by_band": band, "market_access_models": models,
              "data_quality_summary": dq, "enumerator_quality": enum}
    for name, t in tables.items():
        t.to_csv(C.TABLES / f"{name}.csv", index=False)
    log.save(C.REPORTS / "decision_log.csv")

    # ---- figures + GIS ---------------------------------------------------------------------------------------
    plots.fig_geographic_distribution(pts, cov)
    plots.fig_records_by_location(cov)
    plots.fig_camp_vs_host(cov_pop, cov, geo_upz)
    plots.fig_insufficient(cov)
    plots.fig_fcs(hh)
    plots.fig_market_access(d_mkt, corr, band)
    plots.fig_gps_quality(df, hh)
    plots.fig_age_sex_pyramid(hh)
    plots.fig_livelihoods(hh)
    plots.fig_timeline(df)
    plots.fig_coverage_map(cov)
    plots.plt.close("all")
    n_pts, n_loc = geo.export_gis(hh, cov)
    geo.build_folium_map(hh, cov, C.MAPS / "monitoring_map.html")

    write_brief(df, hh, cov, bnf, cov_pop, geo_upz, centre, comp, insuff, corr, band_all, models, dq, enum, log, n_pts)
    print(f"Pipeline finished: {len(raw)} raw visits -> {len(df)} clean visits -> {len(hh)} households; "
          f"{n_pts} GPS points and {n_loc} locations exported to gis/")
    return dict(df=df, hh=hh, cov=cov, ref=ref, log=log, tables=tables, centre=centre, d_mkt=d_mkt)


def write_brief(df, hh, cov, bnf, cov_pop, upz, centre, comp, insuff, corr, band_all, models, dq, enum, log, n_pts):
    tot = bnf[bnf["population_type"] == "Total"].iloc[0]
    camp = cov_pop[cov_pop["population_type"] == "Rohingya Camp"].iloc[0]
    host = cov_pop[cov_pop["population_type"] == "Host Community"].iloc[0]
    crit = insuff[insuff["coverage_status"] == "Critical gap"]
    tk = upz[(upz["upazila"] == "Teknaf") & (upz["population_type"] == "Rohingya Camp")].iloc[0]
    uk = upz[(upz["upazila"] == "Ukhia") & (upz["population_type"] == "Rohingya Camp")].iloc[0]
    r_all, r_camp, r_host = corr["spearman_rho"].tolist()
    m1 = models[(models["model"].str.startswith("M1")) & (models["term"] == "market_distance_km")].iloc[0]
    m3 = models[(models["model"].str.startswith("M3")) & (models["term"] == "market_distance_km")].iloc[0]
    worst = enum.iloc[0]
    unusable = dq.loc[dq["check"].str.startswith("Not usable"), "share_of_visits"].iloc[0]

    ins_view = insuff[["location_name", "population_type", "access_level", "households_monitored",
                       "target_sample_hh", "coverage_ratio", "additional_hh_needed", "reason"]].copy()
    ins_view["coverage_ratio"] = (ins_view["coverage_ratio"] * 100).round(0).astype(int).astype(str) + "%"
    cp = cov_pop[["population_type", "locations", "registered_bnf_hh", "target_sample_hh", "households_monitored",
                  "coverage_ratio", "locations_insufficient"]].copy()
    cp["coverage_ratio"] = (cp["coverage_ratio"] * 100).round(0).astype(int).astype(str) + "%"
    uk_view = upz[["upazila", "population_type", "registered_bnf_hh", "target_sample_hh", "households_monitored",
                   "coverage_ratio"]].copy()
    uk_view["coverage_ratio"] = (uk_view["coverage_ratio"] * 100).round(0).astype(int).astype(str) + "%"

    bnf_view = pd.DataFrame({
        "population": bnf["population_type"],
        "households": bnf["households"].astype(int),
        "individuals (age-sex disaggregated)": bnf["individuals_disaggregated"].astype(int),
        "complete age-sex data": (bnf["age_sex_completeness"] * 100).round(1).astype(str) + "%",
        "female-headed HH": (bnf["female_headed_share"] * 100).round(1).astype(str) + "%"})
    band_view = band_all.assign(
        pct_poor_or_borderline=(band_all["pct_poor_or_borderline"] * 100).round(0).astype(int).astype(str) + "%",
        mean_fcs=band_all["mean_fcs"].round(1))

    txt = f"""# Monitoring Data Brief - Livelihoods Monitoring, Cox's Bazar (SYNTHETIC DATA)

*Auto-generated by `python -m src.run_pipeline`. All figures come from synthetic practice data - not real programme results.*

Reporting window: {C.PERIOD_START} to {C.PERIOD_END}. Unit of analysis: unique beneficiary household (latest visit).

## 1. Headline numbers
- **{int(tot['households'])} beneficiary households** monitored in **{len(cov)} locations** ({int(camp['locations'])} Rohingya camps, {int(host['locations'])} host-community unions); {len(df)} visits after cleaning ({len(df) - len(hh)} were repeat visits and are not double-counted).
- **{int(tot['individuals_disaggregated']):,} individuals** reached with complete sex-and-age disaggregation ({tot['age_sex_completeness']:.1%} of households have complete age-sex data).
- Female-headed households: {tot['female_headed_share']:.1%}.

{md_table(bnf_view)}

## 2. Geographic distribution of monitoring records
- Usable GPS for **{n_pts} of {len(hh)} households** ({n_pts / len(hh):.0%}); the rest are excluded from point maps (see section 6).
- The monitoring centre of gravity is **{centre['shift_km']} km {centre['direction']}** of the caseload's centre of gravity: monitoring is concentrated in the northern Ukhia camps; the three best-covered locations hold {centre['top3_share']:.0%} of all monitored households.

{md_table(uk_view)}

## 3. Camp vs host community coverage
- Overall coverage is similar - camps **{camp['coverage_ratio']:.0%}**, host community **{host['coverage_ratio']:.0%}** of target - but this hides a large geographic gap: Teknaf camps reach only **{tk['coverage_ratio']:.0%}** of target against **{uk['coverage_ratio']:.0%}** in Ukhia camps.
- {int(camp['locations_insufficient'])} of {int(camp['locations'])} camps and {int(host['locations_insufficient'])} of {int(host['locations'])} host-community unions have insufficient monitoring data.

{md_table(cp)}

## 4. Locations with insufficient monitoring data
Rule: coverage < {C.COVERAGE_INSUFFICIENT:.0%} of target, or < {C.GPS_USABLE_MIN_SHARE:.0%} usable GPS. A location with fewer than {C.MIN_N_LOCATION_ESTIMATE} valid FCS records is not reported separately.

{md_table(ins_view)}

## 5. Market access and food security
- Households farther from a market have lower Food Consumption Scores: Spearman rho = **{r_host:.2f}** in host communities, **{r_camp:.2f}** in camps, but only **{r_all:.2f}** when the two groups are pooled.
- The pooled estimate is weak because camps are closer to markets yet poorer: a model on distance alone gives {m1['coef']:.2f} FCS points per km, while controlling for population group, income, IGA participation and cultivation gives **{m3['coef']:.2f} points per km** (95% CI about +/-{1.96 * m3['se']:.2f}).
- This is an association in cross-sectional monitoring data, not proof that distance causes food insecurity.

{md_table(band_view)}

## 6. Data quality
- **{unusable:.0%} of visits cannot be used for GPS mapping** (missing, far from location, copy-pasted or accuracy > {C.GPS_MAX_M} m).
- Enumerator **{worst['enumerator_id']}** has the highest share of unreliable interviews ({worst['flag_rate']:.0%} straight-lined or < {C.SHORT_INTERVIEW_MIN} min).
- {len(log.rows)} cleaning decisions are documented in `reports/decision_log.csv`.

{md_table(dq.assign(share_of_visits=(dq['share_of_visits'] * 100).round(1).astype(str) + '%'))}

## 7. Recommended actions (rule-based, for field-team review)
1. **Prioritise catch-up monitoring** in {', '.join(crit['location_name'])} (critical gaps, {int(crit['additional_hh_needed'].sum())} more households needed to reach 70% of target).
2. **Re-balance sampling** between Ukhia and Teknaf: Teknaf camps hold {int(tk['registered_bnf_hh']):,} registered households but only {tk['share_of_monitoring']:.0%} of monitoring records.
3. **Supervise enumerator {worst['enumerator_id']}**: re-visit a sample of their households before their FCS data is used in reporting.
4. **Enforce GPS rules in the data-collection form** (accuracy constraint <= {C.GPS_ACCEPTABLE_M} m, block 0,0 and out-of-district coordinates, require location confirmation).
5. **Verify flagged yield and area outliers** with the field team before reporting crop productivity.
6. **Report food security by population group and by market-distance band**, not as a single pooled figure.

## 8. Limitations
- Synthetic data; coordinates are approximate and not real household locations.
- Monitoring households are a target-based sample, not a random sample: results describe monitored households only.
- FCS thresholds ({C.FCS_POOR_MAX}/{C.FCS_BORDERLINE_MAX}) are the standard WFP cut-offs; confirm the cut-offs agreed with the country office.
- Income is converted at a planning rate of {C.BDT_PER_USD:g} BDT/USD.
"""
    (C.REPORTS / "donor_eda_summary.md").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--regenerate", action="store_true", help="rebuild synthetic raw data first")
    run(ap.parse_args().regenerate)
