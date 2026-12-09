# QGIS guide: map the monitoring GPS data (works natively on macOS)

**Files used:** `gis/monitoring_points.csv` (or `.geojson`) and `gis/location_coverage.csv` (or `.geojson`). All are EPSG:4326.

## 1. Install and start
1. Download the macOS installer from <https://qgis.org/download/> (choose the Apple-silicon build if offered). If macOS blocks the first launch: *System Settings > Privacy & Security > Open Anyway*.
2. `Project > New`. Check that the project CRS (bottom-right) is **EPSG:4326**.

## 2. Add a basemap
`Browser` panel > **XYZ Tiles** > double-click **OpenStreetMap**. If it is missing: right-click *XYZ Tiles > New Connection*, URL `https://tile.openstreetmap.org/{z}/{x}/{y}.png`, max zoom 19. Keep the OpenStreetMap attribution on any exported map and follow the OSM tile-usage policy (light use only).

## 3. Add the GPS points
`Layer > Add Layer > Add Delimited Text Layer`
* File: `gis/monitoring_points.csv`
* Geometry: *Point coordinates* - X field `longitude`, Y field `latitude`, Geometry CRS `EPSG:4326`
* `Add`.

(Alternative: `Layer > Add Layer > Add Vector Layer` and choose `monitoring_points.geojson` - no field mapping needed.)

## 4. Add the location coverage layer
Repeat step 3 with `gis/location_coverage.csv`, X = `centroid_lon`, Y = `centroid_lat`. (The GeoJSON version has the geometry built in.)

## 5. Style the layers
| Layer | Symbology | Field |
|---|---|---|
| Points - population | *Categorized* | `population_type` (orange = camp, green = host) |
| Points - food security | *Categorized* | `fcs_category` (Poor red, Borderline orange, Acceptable green) |
| Points - density | *Heatmap* renderer | none |
| Location coverage | *Categorized* | `coverage_status` (Critical gap dark red, Insufficient orange, Adequate light blue, Target met dark blue) |
| Location coverage - size | Symbol > *Size* > data-defined override > Assistant | `registered_bnf_hh` |

Add labels: `Layer Properties > Labels > Single Labels`, value `location_name`.

## 6. Spatial analysis (Processing Toolbox, `Cmd+Alt+T`)
No extra data needed:
1. **Create grid** (hexagons, ~1.5 km) over the points layer extent, then **Count points in polygon** -> number of monitored households per hexagon. Hexagons with registered caseload but zero points show spatial gaps.
2. **Voronoi polygons** around `location_coverage` centres -> catchment areas coloured by `coverage_status`.

With administrative or camp boundaries (download from the Humanitarian Data Exchange, <https://data.humdata.org>; check each dataset's licence) use **Count points in polygon** per union/camp and compare with registered households.

## 7. Distances and buffers (use a metric CRS)
Degrees are not metres. Reproject first: `Processing > Reproject layer` -> **EPSG:32646 (WGS 84 / UTM zone 46N)**. Then `Buffer` (e.g. 1 km) or `Distance to nearest hub`. To study market access spatially, digitise market locations in a new point layer and run **Distance to nearest hub (points)**; compare with the self-reported `market_distance_km`.

## 8. Export a donor-ready map
`Project > New Print Layout` > add Map, Legend, Scale bar, North arrow, Title and a source note ("Synthetic data - GPS accuracy <= 50 m only") > `Export as PDF/Image`.
Save the project (`Project > Save As .qgz`) with **relative paths** (`Project Properties > General > Save paths: Relative`) so the repo stays portable.

## 9. Quality checklist before sharing a map
- Only `gps_usable` points are plotted (already filtered in the export).
- Legend states what marker size and colour mean.
- Data source, date, projection and "synthetic" note are on the map.
- Household points are shown at village/camp scale only; for real data, apply the organisation's data-protection rules (aggregate or jitter points before publishing).
