"""Generate SYNTHETIC livelihoods-monitoring data for Rohingya camps and host community
(Cox's Bazar, Bangladesh).

*** No real data is used. Locations are real place names with APPROXIMATE centroids, but all
households, counts, incomes, scores and coordinates are invented for portfolio / training use. ***

Outputs
  data/raw/location_reference.csv      sampling frame: registered beneficiaries + monitoring target
  data/raw/monitoring_records_raw.csv  household monitoring visits with realistic field-data problems

Run:  python -m src.generate_synthetic_data
"""
import numpy as np
import pandas as pd

from src import config as C

# code, name, population, upazila, lat, lon, registered BNF households, access, achievement range
LOCATIONS = [
    ("CMP-01", "Camp 1E", "Rohingya Camp", "Ukhia", 21.2150, 92.1450, 1250, "Easy", (0.95, 1.25)),
    ("CMP-02", "Camp 1W", "Rohingya Camp", "Ukhia", 21.2180, 92.1380, 980, "Easy", (0.85, 1.10)),
    ("CMP-03", "Camp 2E", "Rohingya Camp", "Ukhia", 21.2050, 92.1480, 1100, "Moderate", (0.60, 0.90)),
    ("CMP-04", "Camp 4", "Rohingya Camp", "Ukhia", 21.1930, 92.1600, 1500, "Easy", (1.10, 1.40)),
    ("CMP-05", "Camp 6", "Rohingya Camp", "Ukhia", 21.1850, 92.1520, 870, "Moderate", (0.55, 0.85)),
    ("CMP-06", "Camp 8W", "Rohingya Camp", "Ukhia", 21.1800, 92.1700, 1700, "Easy", (1.05, 1.35)),
    ("CMP-07", "Camp 12", "Rohingya Camp", "Ukhia", 21.1650, 92.1600, 1050, "Moderate", (0.60, 0.95)),
    ("CMP-08", "Camp 15", "Rohingya Camp", "Ukhia", 21.1500, 92.1550, 1400, "Moderate", (0.55, 0.85)),
    ("CMP-09", "Camp 17", "Rohingya Camp", "Ukhia", 21.1400, 92.1450, 800, "Difficult", (0.00, 0.00)),
    ("CMP-10", "Camp 20 Ext", "Rohingya Camp", "Ukhia", 21.1250, 92.1650, 600, "Difficult", (0.20, 0.40)),
    ("CMP-11", "Camp 24 (Leda)", "Rohingya Camp", "Teknaf", 20.9650, 92.2450, 1300, "Difficult", (0.15, 0.40)),
    ("CMP-12", "Camp 26 (Nayapara)", "Rohingya Camp", "Teknaf", 20.9300, 92.2650, 1600, "Difficult", (0.25, 0.50)),
    ("HST-01", "Palongkhali", "Host Community", "Ukhia", 21.2000, 92.1100, 900, "Easy", (1.00, 1.30)),
    ("HST-02", "Rajapalong", "Host Community", "Ukhia", 21.1500, 92.1350, 700, "Easy", (0.85, 1.15)),
    ("HST-03", "Haldiapalong", "Host Community", "Ukhia", 21.1650, 92.1800, 650, "Moderate", (0.70, 1.00)),
    ("HST-04", "Jaliapalong", "Host Community", "Ukhia", 21.1300, 92.1000, 500, "Difficult", (0.05, 0.20)),
    ("HST-05", "Ratnapalong", "Host Community", "Ukhia", 21.1700, 92.0900, 600, "Moderate", (0.60, 0.90)),
    ("HST-06", "Whykong", "Host Community", "Teknaf", 20.9600, 92.2400, 750, "Moderate", (0.55, 0.85)),
    ("HST-07", "Nhilla", "Host Community", "Teknaf", 20.9350, 92.2850, 550, "Moderate", (0.70, 1.00)),
    ("HST-08", "Baharchhara", "Host Community", "Teknaf", 20.8800, 92.2900, 480, "Difficult", (0.20, 0.45)),
    ("HST-09", "Teknaf Sadar", "Host Community", "Teknaf", 20.8600, 92.3000, 850, "Easy", (0.90, 1.20)),
    ("HST-10", "Sabrang", "Host Community", "Teknaf", 20.7900, 92.3200, 420, "Difficult", (0.10, 0.35)),
]

INTERVENTIONS = {
    "Rohingya Camp": (["Home gardening kit", "Nutrition & farming training", "Cash+ / IGA grant",
                       "Livestock & poultry support"], [0.38, 0.27, 0.20, 0.15]),
    "Host Community": (["Livestock & poultry support", "Home gardening kit", "Aquaculture support",
                        "Cash+ / IGA grant", "Agroforestry / tree planting"],
                       [0.28, 0.22, 0.14, 0.20, 0.16]),
}
IG_ACTIVITIES = {
    "Rohingya Camp": (["Poultry rearing", "Tailoring", "Petty trade", "Vegetable sales"], [0.3, 0.2, 0.3, 0.2]),
    "Host Community": (["Poultry rearing", "Livestock fattening", "Fish drying", "Vegetable sales", "Petty trade"],
                       [0.2, 0.25, 0.15, 0.2, 0.2]),
}
HOST_CROPS = (["Rice", "Vegetables", "Pulses", "Maize", "Chilli", "Groundnut"],
              [0.45, 0.25, 0.08, 0.07, 0.08, 0.07])
YIELD_KG_PER_DECIMAL = {"Rice": 17, "Vegetables": 70, "Pulses": 5, "Maize": 24, "Chilli": 10, "Groundnut": 8}
FOOD_BASE = {"fcs_staples": 6.9, "fcs_pulses": 2.2, "fcs_vegetables": 3.6, "fcs_fruit": 0.8,
             "fcs_meat_fish_eggs": 1.0, "fcs_dairy": 0.5, "fcs_sugar": 3.5, "fcs_oil": 5.8,
             "fcs_condiments": 5.5}
FOOD_SLOPE = {"fcs_staples": 0.15, "fcs_pulses": 0.8, "fcs_vegetables": 0.9, "fcs_fruit": 0.7,
              "fcs_meat_fish_eggs": 0.9, "fcs_dairy": 0.7, "fcs_sugar": 0.4, "fcs_oil": 0.35,
              "fcs_condiments": 0.3}
AGE_SEX_PROBS = [0.070, 0.075, 0.170, 0.180, 0.260, 0.200, 0.025, 0.020]  # matches AGE_SEX_COLS order


def _draw(rng, spec):
    """Weighted choice from a (options, probabilities) pair."""
    return rng.choice(spec[0], p=spec[1])


def build_location_reference():
    rows = []
    for code, name, pop, upz, lat, lon, reg, access, _ in LOCATIONS:
        rows.append({
            "location_id": code, "location_name": name, "population_type": pop, "upazila": upz,
            "centroid_lat": lat, "centroid_lon": lon, "registered_bnf_hh": reg,
            "target_sample_hh": max(C.SAMPLE_MIN, round(C.SAMPLE_FRACTION * reg)),
            "access_level": access,
        })
    return pd.DataFrame(rows)


def _household_frame(ref, rng):
    """One row per household (first visit) with clean 'true' values."""
    ach = {l[0]: l[8] for l in LOCATIONS}
    recs = []
    for _, r in ref.iterrows():
        lo, hi = ach[r.location_id]
        n = int(round(r.target_sample_hh * rng.uniform(lo, hi))) if hi > 0 else 0
        for k in range(1, n + 1):
            recs.append({"hh_id": f"HH-{r.location_id}-{k:04d}", "location_id": r.location_id,
                         "population_type": r.population_type, "upazila": r.upazila,
                         "location_name": r.location_name, "access_level": r.access_level,
                         "c_lat": r.centroid_lat, "c_lon": r.centroid_lon})
    hh = pd.DataFrame(recs)
    n = len(hh)
    camp = (hh["population_type"] == "Rohingya Camp").to_numpy()
    diff = (hh["access_level"] == "Difficult").to_numpy()

    # dates, people ---------------------------------------------------------------
    start = pd.Timestamp("2026-01-15")
    hh["survey_date"] = start + pd.to_timedelta(rng.integers(0, 300, n), unit="D")
    hh["enumerator_id"] = [f"E{int(x):02d}" for x in rng.integers(1, 11, n)]
    hh["intervention_type"] = [
        _draw(rng, INTERVENTIONS[p]) for p in hh["population_type"]]
    hh["respondent_sex"] = rng.choice(["Female", "Male"], n, p=[0.72, 0.28])
    hh["respondent_age"] = np.clip(rng.normal(37, 11, n), 18, 75).round().astype(int)
    hh["hh_head_sex"] = np.where(rng.random(n) < np.where(camp, 0.20, 0.14), "Female", "Male")
    hh["interview_duration_min"] = np.clip(rng.normal(32, 8, n), 14, 70).round().astype(int)

    # age-sex structure --------------------------------------------------------------------
    size = np.clip(np.round(rng.normal(np.where(camp, 5.4, 4.8), 1.7)), 2, 12).astype(int)
    counts = np.array([rng.multinomial(s, AGE_SEX_PROBS) for s in size])
    cols = list(C.AGE_SEX_COLS)
    adult_idx = cols.index("f_18_59")
    counts[counts[:, adult_idx] + counts[:, cols.index("m_18_59")] == 0, adult_idx] = 1
    for j, c in enumerate(cols):
        hh[c] = counts[:, j]
    hh["hh_size_reported"] = counts.sum(axis=1)

    # livelihoods ------------------------------------------------------------------------------
    base_inc = np.exp(rng.normal(np.where(camp, np.log(3800), np.log(10500)), 0.55))
    ig = rng.random(n) < np.where(camp, 0.38, 0.45)
    ig_inc = np.where(ig, np.exp(rng.normal(np.log(2600), 0.5, n)), 0)
    hh["ig_participant"] = np.where(ig, "Yes", "No")
    hh["ig_activity"] = [_draw(rng, IG_ACTIVITIES[p]) if g else "None"
                         for p, g in zip(hh["population_type"], ig)]
    hh["ig_income_bdt"] = (np.round(ig_inc / 50) * 50)
    hh["monthly_income_bdt"] = np.round((base_inc + ig_inc) / 50) * 50

    dist = np.where(camp, rng.gamma(2, 0.8, n) + 0.2, rng.gamma(2, 1.8, n) + 0.4)
    dist = dist + np.where(diff, np.where(camp, 0.6, 1.5), 0)
    hh["market_distance_km"] = dist.round(2)
    hh["travel_time_min"] = np.clip(np.round(dist * np.where(camp, 14, 10) + rng.normal(5, 3, n)), 3, None)

    cult = rng.random(n) < np.where(camp, 0.18, 0.78)
    area = np.where(camp, np.round(rng.uniform(0.1, 1.5, n), 2),
                    np.clip(np.exp(rng.normal(np.log(26), 0.65, n)), 3, 200).round(1))
    area = np.where(cult, area, 0.0)
    crop = np.array([("Vegetables" if c else _draw(rng, HOST_CROPS)) if k else None
                     for c, k in zip(camp, cult)], dtype=object)
    yld = np.array([YIELD_KG_PER_DECIMAL[c] if c else np.nan for c in crop], dtype=float)
    yld = np.where(camp & cult, 40.0, yld) * np.exp(rng.normal(0, 0.25, n))
    prod = np.where(cult, area * yld, np.nan)
    hh["cultivated_area"] = area
    hh["area_unit"] = "decimal"
    hh["main_crop"] = crop
    hh["crop_production_kg"] = np.round(prod, 1)

    # latent food-security level -> 9 food-group frequencies ---------------------------------
    def z(x):
        return (x - np.nanmean(x)) / np.nanstd(x)
    latent = (-0.45 * z(dist) + 0.40 * z(np.log(base_inc + ig_inc)) + 0.25 * ig
              + 0.20 * cult - 0.35 * camp + rng.normal(0, 0.9, n))
    zl = z(latent)
    for col in C.FCS_WEIGHTS:
        hh[col] = np.clip(np.rint(FOOD_BASE[col] + FOOD_SLOPE[col] * zl + rng.normal(0, 1.1, n)), 0, 7).astype(int)

    # GPS ---------------------------------------------------------------------------------------
    hh["latitude"] = (hh["c_lat"] + rng.normal(0, 0.005, n)).round(6)
    hh["longitude"] = (hh["c_lon"] + rng.normal(0, 0.005, n)).round(6)
    acc = np.exp(rng.normal(np.log(9), 0.6, n)) * np.where(camp, 1.4, 1.0) * np.where(diff, 1.2, 1.0)
    tail = rng.random(n) < 0.04
    acc = np.where(tail, acc * rng.uniform(4, 10, n), acc)
    hh["gps_accuracy_m"] = np.clip(acc, 2, 150).round(1)
    return hh


def _add_revisits(hh, rng, share=0.10):
    """Some households are monitored twice (panel visits) - counting unique HH matters."""
    cand = hh[hh["survey_date"] < pd.Timestamp("2026-08-15")]
    rev = cand.sample(frac=share * len(hh) / len(cand), random_state=int(rng.integers(1e6))).copy()
    rev["survey_date"] = (rev["survey_date"] + pd.to_timedelta(rng.integers(60, 150, len(rev)), unit="D")
                          ).clip(upper=pd.Timestamp("2026-11-25"))
    for col in C.FCS_WEIGHTS:
        rev[col] = np.clip(rev[col] + np.rint(rng.normal(0, 1, len(rev))).astype(int), 0, 7)
    rev["gps_accuracy_m"] = np.clip(rev["gps_accuracy_m"] * rng.uniform(0.7, 1.3, len(rev)), 2, 150).round(1)
    rev["interview_duration_min"] = np.clip(rev["interview_duration_min"] + rng.integers(-4, 5, len(rev)), 14, 70)
    return pd.concat([hh, rev], ignore_index=True)


def _inject_errors(df, ref, rng):
    """Add the kinds of problems seen in real mobile-collected monitoring data."""
    n = len(df)
    used_gps = set()

    def pick(k, pool=None):
        pool = np.arange(n) if pool is None else np.asarray(pool)
        return rng.choice(pool, size=min(k, len(pool)), replace=False)

    # enumerator E07: rushed interviews + straight-lining -------------------------------------
    e07 = np.where(df["enumerator_id"] == "E07")[0]
    short = pick(int(len(e07) * 0.6), e07)
    df.loc[short, "interview_duration_min"] = rng.integers(4, 9, len(short))
    for i in pick(int(len(e07) * 0.35), e07):
        df.loc[i, list(C.FCS_WEIGHTS)] = 7

    # text variants -------------------------------------------------------------------------------
    pop_variants = {"Rohingya Camp": ["Camp", "rohingya camp", "ROHINGYA CAMP"],
                    "Host Community": ["Host", "host community", "HOST COMMUNITY"]}
    for i in pick(int(n * 0.05)):
        df.at[i, "population_type"] = rng.choice(pop_variants[df.at[i, "population_type"]])
    for i in pick(int(n * 0.04)):
        v = df.at[i, "location_name"]
        df.at[i, "location_name"] = v.upper() if rng.random() < 0.5 else v + " "
    sex_variants = {"Female": ["F", "female"], "Male": ["M", "male"]}
    for i in pick(int(n * 0.06)):
        df.at[i, "respondent_sex"] = rng.choice(sex_variants[df.at[i, "respondent_sex"]])

    # dates ----------------------------------------------------------------------------------------
    df["survey_date"] = df["survey_date"].dt.strftime("%Y-%m-%d")
    for i in pick(4):
        df.at[i, "survey_date"] = "2027-0" + str(rng.integers(1, 4)) + "-15"      # future
    for i in pick(3):
        df.at[i, "survey_date"] = "2025-11-" + str(rng.integers(10, 28))          # before programme

    # age-sex ------------------------------------------------------------------------------------------
    age_cols = list(C.AGE_SEX_COLS)
    df[age_cols] = df[age_cols].astype(float)
    for i in pick(30):
        df.at[i, "hh_size_reported"] = max(1, df.at[i, "hh_size_reported"] + rng.choice([-3, -2, -1, 1, 2, 3]))
    for i in pick(2):
        df.at[i, rng.choice(age_cols)] = -1
    for i in pick(12):
        df.at[i, rng.choice(age_cols)] = np.nan

    # income ----------------------------------------------------------------------------------------------
    df["monthly_income_bdt"] = df["monthly_income_bdt"].astype(float)
    for i in pick(int(n * 0.05)):
        df.at[i, "monthly_income_bdt"] = np.nan
    for i in pick(2):
        df.at[i, "monthly_income_bdt"] = -abs(df.at[i, "monthly_income_bdt"])
    for i in pick(6):
        df.at[i, "monthly_income_bdt"] = df.at[i, "monthly_income_bdt"] * 12      # annual typed as monthly

    # market distance --------------------------------------------------------------------------------------
    df["market_distance_km"] = df["market_distance_km"].astype(float)
    for i in pick(int(n * 0.04)):
        df.at[i, "market_distance_km"] = np.nan
    for i in pick(4):
        df.at[i, "market_distance_km"] = float(rng.integers(400, 4500))           # metres typed as km
    for i in pick(2):
        df.at[i, "market_distance_km"] = float(rng.integers(45, 90))              # impossible
    for i in pick(5):
        df.at[i, "travel_time_min"] = 5                                          # inconsistent with distance

    # cultivated area / production ---------------------------------------------------------------------------
    df["cultivated_area"] = df["cultivated_area"].astype(float)
    host_cult = np.where((df["population_type"].str.lower().str.contains("host")) & (df["cultivated_area"] > 0))[0]
    for i in pick(int(len(host_cult) * 0.03), host_cult):
        df.at[i, "cultivated_area"] = round(df.at[i, "cultivated_area"] / 100, 3)
        df.at[i, "area_unit"] = "acre"                                           # legit different unit
    for i in pick(4, host_cult):
        df.at[i, "cultivated_area"] = float(rng.integers(400, 900))              # impossible smallholding
    for i in pick(5, host_cult):
        df.at[i, "crop_production_kg"] = df.at[i, "crop_production_kg"] * 10     # extra zero
    for i in pick(int(n * 0.03)):
        df.at[i, "crop_production_kg"] = np.nan

    # FCS days ---------------------------------------------------------------------------------------------------
    fcs_cols = list(C.FCS_WEIGHTS)
    df[fcs_cols] = df[fcs_cols].astype(float)
    for i in pick(6):
        df.at[i, rng.choice(fcs_cols)] = 8
    for i in pick(2):
        df.at[i, rng.choice(fcs_cols)] = -1
    for i in pick(int(n * 0.015)):
        df.at[i, rng.choice(fcs_cols)] = np.nan

    # GPS --------------------------------------------------------------------------------------------------------------
    df["gps_accuracy_m"] = df["gps_accuracy_m"].astype(float)
    for i in pick(int(n * 0.03)):
        df.at[i, "gps_accuracy_m"] = np.nan
    for i in pick(6):
        df.at[i, "gps_accuracy_m"] = 999.0                                       # device default
    for i in pick(int(n * 0.025)):
        df.loc[i, ["latitude", "longitude"]] = np.nan
        used_gps.add(i)
    for k, idx in [("swap", 6), ("zero", 5), ("sign", 4), ("digit", 3)]:
        for i in pick(idx, [j for j in range(n) if j not in used_gps]):
            used_gps.add(i)
            lat, lon = df.at[i, "latitude"], df.at[i, "longitude"]
            if k == "swap":
                df.at[i, "latitude"], df.at[i, "longitude"] = lon, lat
            elif k == "zero":
                df.at[i, "latitude"], df.at[i, "longitude"] = 0.0, 0.0
            elif k == "sign":
                df.at[i, "longitude"] = -abs(lon)
            else:
                df.at[i, "latitude"] = round(lat / 10, 6)
    for i in pick(10, [j for j in range(n) if j not in used_gps]):               # wrong place (mislabelled)
        used_gps.add(i)
        other = ref[ref["location_id"] != df.at[i, "location_id"]].sample(1, random_state=int(rng.integers(1e6))).iloc[0]
        df.at[i, "latitude"] = round(other.centroid_lat + rng.normal(0, 0.004), 6)
        df.at[i, "longitude"] = round(other.centroid_lon + rng.normal(0, 0.004), 6)
    # copy-pasted GPS: same enumerator, same coordinates, several households
    grp = df[~df.index.isin(used_gps)].groupby(["enumerator_id", "location_id"]).size()
    for (enum, loc) in grp[grp >= 6].index[:5]:
        rows = df.index[(df["enumerator_id"] == enum) & (df["location_id"] == loc) & ~df.index.isin(used_gps)][:4]
        for i in rows[1:]:
            df.loc[i, ["latitude", "longitude"]] = df.loc[rows[0], ["latitude", "longitude"]].to_numpy()
            used_gps.add(i)

    # remarks -----------------------------------------------------------------------------------------------------------------
    df["remarks"] = ""
    notes = ["GPS taken indoors", "Respondent absent, neighbour answered", "Re-visit needed",
             "Late submission", "Road access limited (rain)"]
    for i in pick(int(n * 0.05)):
        df.at[i, "remarks"] = rng.choice(notes)

    # exact duplicate submissions (form re-sent) -------------------------------------------------------------------------------
    dup = df.sample(10, random_state=3)
    return pd.concat([df, dup], ignore_index=True)


RAW_ORDER = (["record_id", "hh_id", "survey_date", "enumerator_id", "population_type", "location_id",
              "location_name", "upazila", "intervention_type", "latitude", "longitude", "gps_accuracy_m",
              "interview_duration_min", "respondent_sex", "respondent_age", "hh_head_sex"]
             + list(C.AGE_SEX_COLS) +
             ["hh_size_reported", "ig_participant", "ig_activity", "ig_income_bdt", "monthly_income_bdt",
              "market_distance_km", "travel_time_min", "cultivated_area", "area_unit", "main_crop",
              "crop_production_kg"] + list(C.FCS_WEIGHTS) + ["remarks"])


def generate(seed=C.SEED, write=True):
    rng = np.random.default_rng(seed)
    ref = build_location_reference()
    hh = _household_frame(ref, rng)
    df = _add_revisits(hh, rng)
    df = df.sort_values("survey_date").reset_index(drop=True)
    df["record_id"] = [f"MON-{i:05d}" for i in range(1, len(df) + 1)]
    df = _inject_errors(df, ref, rng)
    df = df.sample(frac=1, random_state=5).reset_index(drop=True)[RAW_ORDER]
    if write:
        C.DATA_RAW.mkdir(parents=True, exist_ok=True)
        ref.to_csv(C.LOCATION_REF, index=False)
        df.to_csv(C.RAW_RECORDS, index=False)
        print(f"Wrote {len(df)} raw records -> {C.RAW_RECORDS}")
        print(f"Wrote {len(ref)} locations   -> {C.LOCATION_REF}")
    return ref, df


if __name__ == "__main__":
    generate()
