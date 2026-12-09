"""Unit tests for the indicator and geo logic that donor numbers depend on."""
import numpy as np
import pandas as pd
import pytest

from src import config as C
from src.analysis import ols
from src.geo import haversine_km, in_bbox
from src.indicators import compute_fcs, coverage_status, fcs_category


def _days(value):
    return pd.DataFrame([{c: value for c in C.FCS_WEIGHTS}])


def test_fcs_extremes():
    assert compute_fcs(_days(0)).iloc[0] == 0
    assert compute_fcs(_days(7)).iloc[0] == 112          # (2+3+1+1+4+4+0.5+0.5) * 7


def test_fcs_partial_answers_give_missing():
    row = _days(5)
    row.loc[0, "fcs_dairy"] = np.nan
    assert np.isnan(compute_fcs(row).iloc[0])


@pytest.mark.parametrize("score,label", [(0, "Poor"), (21, "Poor"), (21.5, "Borderline"),
                                          (35, "Borderline"), (35.5, "Acceptable"), (112, "Acceptable")])
def test_fcs_thresholds(score, label):
    assert fcs_category(pd.Series([score])).iloc[0] == label


@pytest.mark.parametrize("ratio,label", [(0.0, "Critical gap"), (0.39, "Critical gap"), (0.40, "Insufficient"),
                                          (0.69, "Insufficient"), (0.70, "Adequate"), (0.99, "Adequate"),
                                          (1.0, "Target met"), (1.3, "Target met")])
def test_coverage_status(ratio, label):
    assert coverage_status(ratio) == label


def test_haversine_one_degree_latitude():
    assert haversine_km(0, 0, 1, 0) == pytest.approx(111.2, abs=0.2)


def test_haversine_nan_propagates():
    assert np.isnan(haversine_km(np.nan, 92.0, 21.0, 92.0))


def test_bbox_catches_swapped_and_zero():
    lat = np.array([21.2, 92.1, 0.0, 21.2])
    lon = np.array([92.1, 21.2, 0.0, -92.1])
    assert in_bbox(lat, lon).tolist() == [True, False, False, False]


def test_ols_recovers_known_slope():
    rng = np.random.default_rng(0)
    x = rng.normal(size=500)
    y = 3 + 2 * x + rng.normal(scale=0.1, size=500)
    res, r2, n = ols(y, x.reshape(-1, 1), ["x"])
    assert res.loc[res["term"] == "x", "coef"].iloc[0] == pytest.approx(2, abs=0.05)
    assert r2 > 0.99 and n == 500


def test_pipeline_end_to_end(tmp_path):
    """Cleaning on the shipped raw data keeps unique households and removes known problems."""
    from src.clean import clean_records, latest_per_household, load_raw
    raw, ref = load_raw()
    df, log = clean_records(raw, ref)
    hh = latest_per_household(df)
    assert hh["hh_id"].is_unique
    assert not df.duplicated("record_id").any()
    assert df["fcs"].dropna().between(0, 112).all()
    assert df.loc[df["gps_usable"], "latitude"].between(C.BBOX["lat_min"], C.BBOX["lat_max"]).all()
    assert (df["hh_size"].dropna() >= 1).all()
    assert len(log.rows) > 20
