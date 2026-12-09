# Power BI guide: GPS and coverage dashboard

> **Mac note:** as far as I know, Power BI Desktop runs only on Windows. On a MacBook you can (a) use a Windows virtual machine (Parallels, UTM, Windows 365), (b) build reports in the Power BI **web service** (app.powerbi.com) with the same CSV files, or (c) use the QGIS guide and the interactive Leaflet map in `reports/maps/monitoring_map.html`.

## 1. Load data
`Get data > Text/CSV`:
* `gis/monitoring_points.csv` -> table **monitoring_points** (only households with usable GPS)
* `gis/location_coverage.csv` -> table **location_coverage** (all 22 locations, incl. zero-record sites)
* optional: `reports/tables/camp_vs_host_indicators.csv`, `reports/tables/insufficient_locations.csv`

In Power Query make sure `survey_date` is *Date*, `latitude`/`longitude`/`centroid_*` are *Decimal number*, `hh_size` and counts are *Whole number*.

## 2. Model
Relationship: `location_coverage[location_id]` (one) -> `monitoring_points[location_id]` (many). Single direction.

Set data categories (Column tools): `latitude` = *Latitude*, `longitude` = *Longitude* (and `centroid_lat/lon` in `location_coverage`).

## 3. DAX measures
```DAX
Households Monitored = SUM ( location_coverage[households_monitored] )

Target Sample = SUM ( location_coverage[target_sample_hh] )

Coverage % = DIVIDE ( [Households Monitored], [Target Sample] )

Locations Below 70% =
CALCULATE ( COUNTROWS ( location_coverage ), location_coverage[coverage_ratio] < 0.7 )

Avg FCS = AVERAGE ( monitoring_points[fcs] )

FCS Poor or Borderline % =
DIVIDE (
    CALCULATE ( COUNTROWS ( monitoring_points ), monitoring_points[fcs_category] IN { "Poor", "Borderline" } ),
    CALCULATE ( COUNTROWS ( monitoring_points ), NOT ISBLANK ( monitoring_points[fcs_category] ) )
)
```
Why `Coverage %` uses `location_coverage`: `monitoring_points` holds only GPS-usable households (about 91 %), so counting its rows would understate coverage.

## 4. Visuals
| Page | Visual | Fields |
|---|---|---|
| Coverage map | **Azure Maps** (or Map) bubbles | Latitude `centroid_lat`, Longitude `centroid_lon`, Legend `coverage_status`, Size `registered_bnf_hh`, Tooltips `Coverage %`, `reason` |
| Household map | Azure Maps | Latitude/Longitude from `monitoring_points`, Legend `population_type` or `fcs_category` |
| Gap table | Table | `location_name`, `Households Monitored`, `Target Sample`, `Coverage %`, `reason` (filter `data_sufficiency = Insufficient`) |
| Camp vs host | Clustered column | Axis `population_type`, Values `Coverage %` and `FCS Poor or Borderline %` |
| Market access | Scatter | X `market_distance_km`, Y `fcs`, Legend `population_type`, trend line on |

Add slicers for `population_type`, `upazila`, `monitoring_round`. Use the colours from the figures: Critical gap `#b2182b`, Insufficient `#ef8a62`, Adequate `#67a9cf`, Target met `#2166ac`.

## 5. Notes
* If map visuals are greyed out, an administrator must enable *Map and filled map visuals* in the tenant settings.
* Publishing real beneficiary coordinates needs data-protection approval; aggregate to location level for wider audiences.
