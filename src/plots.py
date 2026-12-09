"""All figures. Each function saves a PNG into reports/figures and returns the Matplotlib figure."""
import matplotlib
import matplotlib.pyplot as plt
import matplotlib.ticker
import numpy as np
import pandas as pd
import seaborn as sns

from src import config as C
from src.indicators import bnf_age_sex_table

sns.set_theme(style="whitegrid", context="notebook")
plt.rcParams.update({"figure.dpi": 100, "axes.titleweight": "bold", "axes.titlesize": 12})
NOTE = "Synthetic data for portfolio use - not real programme data"


def _save(fig, name):
    C.FIGURES.mkdir(parents=True, exist_ok=True)
    fig.text(0.99, 0.005, NOTE, ha="right", va="bottom", fontsize=7, color="grey")
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(C.FIGURES / f"{name}.png", dpi=150)
    return fig


def _geo_axes(ax):
    ax.set_aspect(1 / np.cos(np.radians(21.0)))
    ax.set_xlabel("Longitude (E)")
    ax.set_ylabel("Latitude (N)")


def fig_geographic_distribution(pts, cov):
    fig, axes = plt.subplots(1, 2, figsize=(14, 8))
    ax = axes[0]
    for pop, color in C.COLORS.items():
        s = pts[pts["population_type"] == pop]
        ax.scatter(s["longitude"], s["latitude"], s=9, alpha=0.55, color=color, label=f"{pop} (n={len(s)})")
    for i, r in enumerate(cov.sort_values("centroid_lat").itertuples()):
        ax.annotate(r.location_name, (r.centroid_lon, r.centroid_lat), fontsize=6.5, color="#333",
                    xytext=(7 if i % 2 else -7, 4), textcoords="offset points",
                    ha="left" if i % 2 else "right")
    ax.set_title("Monitored households (usable GPS only)")
    ax.legend(loc="lower left", fontsize=8)
    _geo_axes(ax)
    ax = axes[1]
    hb = ax.hexbin(pts["longitude"], pts["latitude"], gridsize=28, cmap="YlOrRd", mincnt=1)
    fig.colorbar(hb, ax=ax, shrink=0.7, label="Households per hexagon")
    ax.scatter(cov["centroid_lon"], cov["centroid_lat"], marker="x", color="k", s=18, label="Location centre")
    ax.set_title("Monitoring density")
    ax.legend(loc="lower left", fontsize=8)
    _geo_axes(ax)
    fig.suptitle("Q3  Where are monitoring records located?", fontsize=14, fontweight="bold")
    return _save(fig, "fig01_geographic_distribution")


def fig_records_by_location(cov):
    d = cov.sort_values(["population_type", "coverage_ratio"], ascending=[False, True]).reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(10, 8))
    ax.barh(d["location_name"], d["households_monitored"], color=d["coverage_status"].map(C.STATUS_COLORS))
    ax.scatter(d["target_sample_hh"], d["location_name"], marker="|", s=260, color="k", linewidths=2, label="Target sample")
    for y, r in enumerate(d.itertuples()):
        ax.text(max(r.households_monitored, r.target_sample_hh) + 3, y, f"{r.coverage_ratio:.0%}", va="center", fontsize=8)
    ax.axhline((d["population_type"] == "Host Community").sum() - 0.5, color="grey", ls=":")
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in C.STATUS_COLORS.values()]
    ax.legend(handles + [plt.Line2D([], [], marker="|", color="k", ls="", markersize=12)],
              list(C.STATUS_COLORS) + ["Target sample"], loc="lower right", fontsize=8)
    ax.set_xlabel("Households monitored (unique HH, latest visit)")
    ax.set_title("Monitoring achieved vs target by location\n(Host communities at bottom, Rohingya camps at top)")
    return _save(fig, "fig02_records_vs_target_by_location")


def fig_camp_vs_host(cov_pop, cov, upz):
    fig, axes = plt.subplots(1, 3, figsize=(16, 5))
    ax = axes[0]
    sns.barplot(data=cov_pop, x="population_type", y="coverage_ratio", hue="population_type", palette=C.COLORS,
                legend=False, ax=ax)
    ax.axhline(C.COVERAGE_INSUFFICIENT, color="#ef8a62", ls="--", label="70 % rule")
    ax.axhline(1, color="k", ls=":", label="Target")
    for i, r in enumerate(cov_pop.itertuples()):
        ax.text(i, r.coverage_ratio + 0.02, f"{r.coverage_ratio:.0%}\n({r.households_monitored}/{r.target_sample_hh})", ha="center", fontsize=9)
    ax.set_ylim(0, 1.2); ax.set_xlabel(""); ax.set_ylabel("Monitored / target households")
    ax.set_title("Overall coverage"); ax.legend(fontsize=8, loc="lower right")
    ax = axes[1]
    st = cov.groupby(["population_type", "coverage_status"]).size().unstack(fill_value=0).reindex(columns=list(C.STATUS_COLORS), fill_value=0)
    st.plot(kind="bar", stacked=True, color=[C.STATUS_COLORS[c] for c in st.columns], ax=ax, rot=0)
    ax.set_xlabel(""); ax.set_ylabel("Number of locations"); ax.set_title("Locations by coverage status")
    ax.legend(fontsize=8, title=None)
    ax = axes[2]
    u = upz.copy(); u["group"] = u["upazila"] + "\n" + u["population_type"].str.replace("Rohingya ", "").str.replace(" Community", "")
    ax.bar(u["group"], u["coverage_ratio"], color=[C.COLORS[p] for p in u["population_type"]])
    ax.axhline(C.COVERAGE_INSUFFICIENT, color="#ef8a62", ls="--"); ax.axhline(1, color="k", ls=":")
    for i, r in enumerate(u.itertuples()):
        ax.text(i, r.coverage_ratio + 0.02, f"{r.coverage_ratio:.0%}", ha="center", fontsize=9)
    ax.set_ylim(0, 1.2); ax.set_ylabel("Monitored / target households"); ax.set_title("Coverage by upazila and population")
    fig.suptitle("Q4  Camp vs host community coverage", fontsize=14, fontweight="bold")
    return _save(fig, "fig03_camp_vs_host_coverage")


def fig_insufficient(cov):
    d = cov.sort_values("coverage_ratio").reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(10, 8))
    ax.hlines(d["location_name"], 0, d["coverage_ratio"], color=d["coverage_status"].map(C.STATUS_COLORS), lw=3)
    ax.scatter(d["coverage_ratio"], d["location_name"], s=70, color=d["coverage_status"].map(C.STATUS_COLORS), zorder=3,
               edgecolor="k")
    ax.axvline(C.COVERAGE_CRITICAL, color="#b2182b", ls="--", lw=1); ax.axvline(C.COVERAGE_INSUFFICIENT, color="#ef8a62", ls="--", lw=1)
    ax.axvline(1, color="k", ls=":", lw=1)
    ax.text(C.COVERAGE_CRITICAL, len(d) - 0.2, " 40 %", color="#b2182b", fontsize=8)
    ax.text(C.COVERAGE_INSUFFICIENT, len(d) - 0.2, " 70 %", color="#ef8a62", fontsize=8)
    for y, r in enumerate(d.itertuples()):
        tag = "no estimate (n<30)" if not r.estimate_ok else ""
        ax.text(max(r.coverage_ratio, 0) + 0.03, y, f"{r.households_monitored}/{r.target_sample_hh} HH  {tag}", va="center", fontsize=7.5)
    ax.set_xlim(0, 1.7); ax.set_xlabel("Coverage = monitored households / target sample")
    ax.set_title("Q5  Locations with insufficient monitoring data\n(red = critical gap, orange = insufficient)")
    return _save(fig, "fig04_insufficient_locations")


def fig_fcs(hh):
    d = hh[hh["fcs_analysis_ok"]]
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    ax = axes[0]
    share = pd.crosstab(d["population_type"], d["fcs_category"], normalize="index")[list(C.FCS_COLORS)] * 100
    share.plot(kind="bar", stacked=True, color=list(C.FCS_COLORS.values()), ax=ax, rot=0)
    for i, (_, row) in enumerate(share.iterrows()):
        base = 0
        for c in share.columns:
            if row[c] > 4:
                ax.text(i, base + row[c] / 2, f"{row[c]:.0f}%", ha="center", va="center", color="white", fontsize=9, fontweight="bold")
            base += row[c]
    ax.set_ylabel("% of households"); ax.set_xlabel(""); ax.set_title("Food consumption groups"); ax.legend(title="FCS", fontsize=8)
    ax = axes[1]
    sns.boxplot(data=d, x="population_type", y="fcs", hue="population_type", palette=C.COLORS, legend=False, ax=ax)
    ax.axhline(C.FCS_POOR_MAX, color="#b2182b", ls="--", lw=1); ax.axhline(C.FCS_BORDERLINE_MAX, color="#fdae61", ls="--", lw=1)
    ax.set_xlabel(""); ax.set_ylabel("Food Consumption Score"); ax.set_title("FCS distribution (dashed: 21 and 35)")
    fig.suptitle("Food security by population group (latest visit, valid records)", fontsize=14, fontweight="bold")
    return _save(fig, "fig05_fcs_by_population")


def fig_market_access(d, corr, band):
    fig, axes = plt.subplots(1, 3, figsize=(18, 5.5))
    ax = axes[0]
    sub = d[d["market_distance_km"] <= 12]
    for pop, color in C.COLORS.items():
        s = sub[sub["population_type"] == pop]
        ax.scatter(s["market_distance_km"], s["fcs"], s=12, alpha=0.35, color=color)
        k, b = np.polyfit(s["market_distance_km"], s["fcs"], 1)
        xs = np.linspace(s["market_distance_km"].min(), s["market_distance_km"].max(), 20)
        ax.plot(xs, k * xs + b, color=color, lw=2.5, label=f"{pop}: {k:+.2f} FCS per km")
    k, b = np.polyfit(sub["market_distance_km"], sub["fcs"], 1)
    xs = np.linspace(0, 12, 20)
    ax.plot(xs, k * xs + b, color="k", ls="--", lw=1.5, label=f"All pooled: {k:+.2f} FCS per km")
    ax.axhline(C.FCS_POOR_MAX, color="#b2182b", ls=":", lw=1); ax.axhline(C.FCS_BORDERLINE_MAX, color="#fdae61", ls=":", lw=1)
    ax.set_xlabel("Distance to nearest market (km)"); ax.set_ylabel("Food Consumption Score")
    ax.set_title("Distance vs FCS"); ax.legend(fontsize=8)
    ax = axes[1]
    sns.barplot(data=band, x="market_band", y="pct_poor_or_borderline", hue="population_type", palette=C.COLORS, ax=ax)
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.set_xlabel("Distance band"); ax.set_ylabel("Poor or borderline FCS"); ax.set_title("Inadequate food consumption by market distance")
    ax.legend(title=None, fontsize=8)
    ax = axes[2]
    c = corr.copy()
    ax.barh(c["group"], c["spearman_rho"], color=["#555", C.COLORS["Rohingya Camp"], C.COLORS["Host Community"]])
    for y, r in enumerate(c.itertuples()):
        ax.text(r.spearman_rho - 0.01, y, f"{r.spearman_rho:.2f}\n(n={r.n})", ha="right", va="center", fontsize=9)
    ax.set_xlim(-0.55, 0); ax.set_xlabel("Spearman correlation (distance vs FCS)"); ax.set_title("Association strength")
    fig.suptitle("Q6  Market access and food security", fontsize=14, fontweight="bold")
    return _save(fig, "fig06_market_access_vs_fcs")


def fig_gps_quality(df, hh):
    fig, axes = plt.subplots(1, 3, figsize=(17, 5))
    ax = axes[0]
    acc = df["gps_accuracy_m"].dropna()
    ax.hist(acc.clip(upper=100), bins=40, color="#7570b3")
    for v, c in [(C.GPS_GOOD_M, "#1a9850"), (C.GPS_ACCEPTABLE_M, "#fdae61"), (C.GPS_MAX_M, "#b2182b")]:
        ax.axvline(v, color=c, ls="--"); ax.text(v + 0.5, ax.get_ylim()[1] * 0.92, f"{v} m", color=c, fontsize=8)
    ax.set_xlabel("Reported GPS accuracy (m, capped at 100)"); ax.set_ylabel("Visits"); ax.set_title("GPS accuracy of collected points")
    ax = axes[1]
    order = ["Good (<=10 m)", "Acceptable (10-30 m)", "Poor (30-50 m)", "Unusable (>50 m)", "Unknown"]
    q = pd.crosstab(hh["population_type"], hh["gps_quality"], normalize="index").reindex(columns=order, fill_value=0) * 100
    q.plot(kind="bar", stacked=True, ax=ax, rot=0, color=["#1a9850", "#a6d96a", "#fdae61", "#b2182b", "#bbbbbb"])
    ax.set_ylabel("% of households"); ax.set_xlabel(""); ax.set_title("GPS quality by population"); ax.legend(fontsize=7, loc="upper right")
    ax = axes[2]
    flags = {"No coordinates": (~df["gps_present"]).sum(), "Far from location (>3 km)": df["flag_gps_far"].sum(),
             "Copy-pasted GPS": df["flag_gps_duplicate"].sum(), "Accuracy > 50 m": (df["gps_quality"] == "Unusable (>50 m)").sum()}
    ax.barh(list(flags), list(flags.values()), color="#b2182b")
    for y, v in enumerate(flags.values()):
        ax.text(v + 1, y, str(int(v)), va="center")
    ax.set_xlabel("Visits flagged"); ax.set_title(f"GPS problems ({int((~df['gps_usable']).sum())} of {len(df)} visits unusable for mapping)")
    fig.suptitle("GPS data quality", fontsize=14, fontweight="bold")
    return _save(fig, "fig07_gps_quality")


def fig_age_sex_pyramid(hh):
    t = bnf_age_sex_table(hh, by=["population_type"])
    fig, axes = plt.subplots(1, 2, figsize=(13, 5), sharey=True)
    for ax, pop in zip(axes, ["Rohingya Camp", "Host Community"]):
        s = t[t["population_type"] == pop].copy()
        s["pct"] = 100 * s["individuals"] / s["individuals"].sum()
        for sex, sign, color in [("Male", -1, "#4393c3"), ("Female", 1, "#d6604d")]:
            x = s[s["sex"] == sex].set_index("age_group")["pct"].reindex(C.AGE_ORDER)
            ax.barh(C.AGE_ORDER, sign * x.values, color=color, label=sex)
            for y, v in enumerate(x.values):
                ax.text(sign * v + sign * 0.4, y, f"{v:.1f}%", va="center", ha="left" if sign > 0 else "right", fontsize=8)
        ax.set_xlim(-25, 25); ax.axvline(0, color="k", lw=0.8)
        ax.set_xticks([-20, -10, 0, 10, 20]); ax.set_xticklabels(["20%", "10%", "0", "10%", "20%"])
        ax.set_title(f"{pop} (n={int(s['individuals'].sum()):,} individuals)"); ax.legend(loc="lower right")
    axes[0].set_ylabel("Age group (years)")
    fig.suptitle("BNF counting: sex- and age-disaggregated beneficiary individuals", fontsize=14, fontweight="bold")
    return _save(fig, "fig08_bnf_age_sex_pyramid")


def fig_livelihoods(hh):
    fig, axes = plt.subplots(1, 3, figsize=(17, 5))
    ax = axes[0]
    d = hh.dropna(subset=["income_per_capita_usd"]).copy()
    d["IGA participant"] = np.where(d["ig_participant_bool"], "Yes", "No")
    sns.boxplot(data=d, x="population_type", y="income_per_capita_usd", hue="IGA participant", ax=ax,
                palette={"Yes": "#66c2a5", "No": "#bdbdbd"}, showfliers=False)
    ax.set_xlabel(""); ax.set_ylabel("Income per person (USD / month)"); ax.set_title("Income generation"); ax.legend(title="IGA", fontsize=8)
    ax = axes[1]
    c = hh[hh["cultivates"]]
    sns.boxplot(data=c, x="population_type", y="cultivated_area_decimal", hue="population_type", palette=C.COLORS, legend=False, ax=ax)
    ax.set_yscale("log"); ax.set_xlabel(""); ax.set_ylabel("Cultivated area (decimal, log scale)")
    ax.set_title(f"Cultivated area ({len(c)} cultivating HH)")
    ax = axes[2]
    v = hh[hh["cultivates"] & hh["main_crop"].eq("Vegetables") & ~hh["flag_yield_outlier"]]
    sns.boxplot(data=v, x="population_type", y="crop_yield_kg_per_decimal", hue="population_type", palette=C.COLORS, legend=False, ax=ax)
    ax.set_xlabel(""); ax.set_ylabel("Vegetable yield (kg per decimal)"); ax.set_title("Vegetable yield (outliers excluded)")
    fig.suptitle("Livelihood indicators", fontsize=14, fontweight="bold")
    return _save(fig, "fig09_livelihoods")


def fig_timeline(df):
    d = df.dropna(subset=["survey_date"]).copy()
    d["month"] = d["survey_date"].dt.to_period("M").dt.to_timestamp()
    m = d.groupby(["month", "population_type"]).size().unstack(fill_value=0)
    fig, ax = plt.subplots(figsize=(11, 4.8))
    m.plot(kind="bar", stacked=True, ax=ax, color=[C.COLORS[c] for c in m.columns], rot=0)
    ax.set_xticklabels([x.strftime("%b") for x in m.index]); ax.set_xlabel("2026"); ax.set_ylabel("Monitoring visits")
    ax2 = ax.twinx(); ax2.plot(range(len(m)), m.sum(axis=1).cumsum().values, color="k", marker="o", lw=1.5); ax2.set_ylabel("Cumulative visits"); ax2.grid(False)
    ax.set_title("Monitoring visits per month (bars) and cumulative total (line)")
    return _save(fig, "fig10_monitoring_timeline")


def fig_coverage_map(cov):
    fig, ax = plt.subplots(figsize=(9, 10))
    for r in cov.sort_values("registered_bnf_hh", ascending=False).itertuples():
        ax.scatter(r.centroid_lon, r.centroid_lat, s=r.registered_bnf_hh / 3, color=C.STATUS_COLORS[r.coverage_status],
                   edgecolor="k", alpha=0.8, marker="o" if r.population_type == "Rohingya Camp" else "s", zorder=3)
    for i, r in enumerate(cov.sort_values("centroid_lat").itertuples()):
        ax.annotate(f"{r.location_name}\n{r.coverage_ratio:.0%}", (r.centroid_lon, r.centroid_lat), fontsize=7,
                    xytext=(11 if i % 2 else -11, 0), textcoords="offset points", ha="left" if i % 2 else "right", va="center")
    handles = [plt.Line2D([], [], marker="o", ls="", color=c, markeredgecolor="k", markersize=10) for c in C.STATUS_COLORS.values()]
    handles += [plt.Line2D([], [], marker="o", ls="", color="w", markeredgecolor="k", markersize=9),
                plt.Line2D([], [], marker="s", ls="", color="w", markeredgecolor="k", markersize=9)]
    ax.legend(handles, list(C.STATUS_COLORS) + ["Rohingya camp", "Host community"], loc="lower left", fontsize=8,
              title="Coverage status\n(marker size = registered HH)")
    ax.set_xlim(92.0, 92.42); _geo_axes(ax)
    ax.set_title("Monitoring coverage status by location")
    return _save(fig, "fig11_location_coverage_map")
