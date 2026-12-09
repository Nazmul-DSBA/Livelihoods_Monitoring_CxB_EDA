# GIS layers

All layers are **WGS84 (EPSG:4326)**, coordinates in `[longitude, latitude]` order. Only points with `gps_usable = True` are exported (valid, near their location, not copy-pasted, accuracy <= 50 m or unknown).

| File | Geometry | Rows | Use |
|---|---|---|---|
| `monitoring_points.geojson` / `.csv` | household points | ~1,144 | point map, density, FCS maps |
| `location_coverage.geojson` / `.csv` | location centres | 22 | coverage-status map (sized by registered households) |

For distance or buffer calculations in QGIS, reproject to **EPSG:32646 (WGS 84 / UTM zone 46N)**, which covers Cox's Bazar (92 deg E). See [`docs/qgis_guide.md`](../docs/qgis_guide.md) and [`docs/powerbi_guide.md`](../docs/powerbi_guide.md).

Coordinates are synthetic. Do not use them for operational mapping.
