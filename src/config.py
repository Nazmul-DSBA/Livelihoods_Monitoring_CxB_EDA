"""Central configuration: paths, thresholds and reporting rules.

Every threshold used in the analysis lives here so a reviewer can see (and change)
the assumptions in one place. Rationale for each rule: docs/methodology.md
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_RAW = ROOT / "data" / "raw"
DATA_INTERIM = ROOT / "data" / "interim"
DATA_PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"
TABLES = REPORTS / "tables"
MAPS = REPORTS / "maps"
GIS = ROOT / "gis"

RAW_RECORDS = DATA_RAW / "monitoring_records_raw.csv"
LOCATION_REF = DATA_RAW / "location_reference.csv"

SEED = 2026

# ---- reporting window -------------------------------------------------------
PERIOD_START = "2026-01-01"
PERIOD_END = "2026-12-01"          # records dated after this are treated as date errors

# ---- GPS quality rules ------------------------------------------------------
# Approximate bounding box of Cox's Bazar district (WGS84)
BBOX = {"lat_min": 20.5, "lat_max": 21.6, "lon_min": 91.9, "lon_max": 92.5}
GPS_GOOD_M = 10                    # <= 10 m  : good
GPS_ACCEPTABLE_M = 30              # <= 30 m  : acceptable
GPS_MAX_M = 50                     # > 50 m   : unusable for mapping
GPS_SENTINEL_M = 500               # 999 / 9999 etc. = device default, not a measurement
MAX_KM_FROM_LOCATION_CENTRE = 3.0  # a household must be near its named camp/union
GPS_DUPLICATE_MIN_HH = 3           # same enumerator + identical coordinates for >= 3 households

# ---- Food Consumption Score (WFP standard 7-day recall) --------------------
FCS_WEIGHTS = {
    "fcs_staples": 2.0,
    "fcs_pulses": 3.0,
    "fcs_vegetables": 1.0,
    "fcs_fruit": 1.0,
    "fcs_meat_fish_eggs": 4.0,
    "fcs_dairy": 4.0,
    "fcs_sugar": 0.5,
    "fcs_oil": 0.5,
    "fcs_condiments": 0.0,
}
FCS_POOR_MAX = 21                  # <= 21 Poor ; <= 35 Borderline ; > 35 Acceptable
FCS_BORDERLINE_MAX = 35            # (alternative 28/42 thresholds are used where oil+sugar are daily)
SHORT_INTERVIEW_MIN = 10           # minutes; shorter interviews are not analysed

# ---- plausibility limits ---------------------------------------------------
INCOME_MAX_BDT = 150_000           # monthly household income above this = entry error
MARKET_KM_MAX = 30                 # larger values: metres typed as km (if >=100) else invalid
CULTIVATED_MAX_DECIMAL = 250       # 2.5 acres: above this is not a smallholder plot
HH_SIZE_MAX = 20
ACRE_TO_DECIMAL = 100
BDT_PER_USD = 122.0                # planning rate - update to the current official rate

# ---- monitoring coverage rules --------------------------------------------
SAMPLE_FRACTION = 0.08             # target = 8 % of registered beneficiary households ...
SAMPLE_MIN = 30                    # ... but never fewer than 30 households per location
COVERAGE_CRITICAL = 0.40           # < 40 %  : Critical gap
COVERAGE_INSUFFICIENT = 0.70       # < 70 %  : Insufficient
COVERAGE_MET = 1.00                # >= 100% : Target met
GPS_USABLE_MIN_SHARE = 0.80        # location needs >= 80 % usable GPS points
MIN_N_LOCATION_ESTIMATE = 30       # minimum valid FCS records for a location-level estimate

# ---- age / sex groups (donor SADD reporting) --------------------------------
AGE_SEX_COLS = {
    "f_0_4": ("Female", "0-4"), "m_0_4": ("Male", "0-4"),
    "f_5_17": ("Female", "5-17"), "m_5_17": ("Male", "5-17"),
    "f_18_59": ("Female", "18-59"), "m_18_59": ("Male", "18-59"),
    "f_60plus": ("Female", "60+"), "m_60plus": ("Male", "60+"),
}
AGE_ORDER = ["0-4", "5-17", "18-59", "60+"]

COLORS = {"Rohingya Camp": "#d95f02", "Host Community": "#1b9e77"}
STATUS_COLORS = {"Critical gap": "#b2182b", "Insufficient": "#ef8a62",
                 "Adequate": "#67a9cf", "Target met": "#2166ac"}
FCS_COLORS = {"Poor": "#b2182b", "Borderline": "#fdae61", "Acceptable": "#1a9850"}
