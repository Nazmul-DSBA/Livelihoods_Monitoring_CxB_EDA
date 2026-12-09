"""Geospatial helpers: distance maths, bounding-box checks and GIS exports (GeoJSON / CSV)."""
import json
import math

import numpy as np
import pandas as pd

from src import config as C


def haversine_km(lat1, lon1, lat2, lon2):
    """Great-circle distance in km. Accepts scalars, arrays or Series (NaN in -> NaN out)."""
    r = 6371.0088
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dphi = p2 - p1
    dlmb = np.radians(lon2) - np.radians(lon1)
    a = np.sin(dphi / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dlmb / 2) ** 2
    return 2 * r * np.arcsin(np.sqrt(a))


def in_bbox(lat, lon, bbox=C.BBOX):
    return (pd.Series(lat).between(bbox["lat_min"], bbox["lat_max"]).to_numpy()
            & pd.Series(lon).between(bbox["lon_min"], bbox["lon_max"]).to_numpy())


def _jsonable(v):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return None
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating,)):
        return None if np.isnan(v) else round(float(v), 4)
    if isinstance(v, (np.bool_, bool)):
        return bool(v)
    if isinstance(v, pd.Timestamp):
        return v.strftime("%Y-%m-%d")
    if v is pd.NaT or v is pd.NA:
        return None
    return str(v) if not isinstance(v, (int, float, str)) else v


def to_geojson(df, lat_col, lon_col, props, path):
    """Write a point GeoJSON (WGS84 / EPSG:4326, coordinates in [lon, lat] order)."""
    feats = []
    for rec in df[[lat_col, lon_col] + props].to_dict("records"):
        if pd.isna(rec[lat_col]) or pd.isna(rec[lon_col]):
            continue
        feats.append({"type": "Feature",
                      "geometry": {"type": "Point", "coordinates": [round(float(rec[lon_col]), 6),
                                                                     round(float(rec[lat_col]), 6)]},
                      "properties": {p: _jsonable(rec[p]) for p in props}})
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"type": "FeatureCollection", "name": path.stem, "features": feats}, f)
    return len(feats)


def export_gis(points, loc_cov):
    """Write the layers used by QGIS and Power BI into gis/."""
    C.GIS.mkdir(parents=True, exist_ok=True)
    pts = points[points["gps_usable"]].copy()
    pts["fcs"] = pts["fcs"].where(pts["fcs_analysis_ok"])
    pts["fcs_category"] = pts["fcs_category"].astype(object).where(pts["fcs_analysis_ok"])
    pts["market_band"] = pts["market_band"].astype(object)
    pts["survey_date"] = pts["survey_date"].dt.strftime("%Y-%m-%d")
    cols = ["record_id", "hh_id", "location_id", "location_name", "population_type", "upazila", "survey_date",
            "monitoring_round", "intervention_type", "latitude", "longitude", "gps_accuracy_m", "gps_quality",
            "hh_size", "fcs", "fcs_category", "market_distance_km", "market_band", "monthly_income_bdt",
            "cultivated_area_decimal"]
    pts = pts[cols]
    pts.to_csv(C.GIS / "monitoring_points.csv", index=False)
    n_pts = to_geojson(pts, "latitude", "longitude", [c for c in cols if c not in ("latitude", "longitude")],
                       C.GIS / "monitoring_points.geojson")
    lc = loc_cov.copy()
    lc_cols = ["location_id", "location_name", "population_type", "upazila", "access_level", "centroid_lat",
               "centroid_lon", "registered_bnf_hh", "target_sample_hh", "households_monitored", "coverage_ratio",
               "coverage_status", "gps_usable_share", "fcs_n", "estimate_ok", "data_sufficiency", "reason"]
    lc = lc[lc_cols]
    lc.to_csv(C.GIS / "location_coverage.csv", index=False)
    n_loc = to_geojson(lc, "centroid_lat", "centroid_lon", [c for c in lc_cols if not c.startswith("centroid")],
                       C.GIS / "location_coverage.geojson")
    return n_pts, n_loc


def build_folium_map(points, loc_cov, path):
    """Interactive Leaflet map (needs internet for the base map tiles when opened)."""
    import folium
    from folium.plugins import MarkerCluster, HeatMap

    m = folium.Map(location=[21.05, 92.19], zoom_start=10, tiles="OpenStreetMap", control_scale=True)
    pts = points[points["gps_usable"]]
    for pop, color in C.COLORS.items():
        grp = folium.FeatureGroup(name=f"Households - {pop}", show=True)
        cluster = MarkerCluster().add_to(grp)
        for r in pts[pts["population_type"] == pop].itertuples():
            fcs = "n/a" if pd.isna(r.fcs) or not r.fcs_analysis_ok else f"{r.fcs:.1f} ({r.fcs_category})"
            folium.CircleMarker([r.latitude, r.longitude], radius=4, color=color, fill=True, fill_opacity=0.8,
                                popup=folium.Popup(f"<b>{r.location_name}</b><br>HH: {r.hh_id}<br>FCS: {fcs}"
                                                   f"<br>GPS: {r.gps_quality}", max_width=220)).add_to(cluster)
        grp.add_to(m)
    heat = folium.FeatureGroup(name="Monitoring density (heat map)", show=False)
    HeatMap(pts[["latitude", "longitude"]].values.tolist(), radius=14, blur=18).add_to(heat)
    heat.add_to(m)
    cov = folium.FeatureGroup(name="Location coverage status", show=True)
    for r in loc_cov.itertuples():
        color = C.STATUS_COLORS[r.coverage_status]
        folium.CircleMarker([r.centroid_lat, r.centroid_lon], radius=7 + r.registered_bnf_hh / 250, color="#222",
                            weight=1, fill=True, fill_color=color, fill_opacity=0.55,
                            tooltip=f"{r.location_name}: {r.coverage_status} ({r.coverage_ratio:.0%})",
                            popup=folium.Popup(f"<b>{r.location_name}</b> ({r.population_type})<br>"
                                               f"Monitored HH: {r.households_monitored} / target {r.target_sample_hh}<br>"
                                               f"Coverage: {r.coverage_ratio:.0%} - {r.coverage_status}<br>"
                                               f"Registered BNF HH: {r.registered_bnf_hh}<br>"
                                               f"Reason: {r.reason}", max_width=280)).add_to(cov)
    cov.add_to(m)
    folium.LayerControl(collapsed=False).add_to(m)
    path.parent.mkdir(parents=True, exist_ok=True)
    m.save(str(path))
