# Churchu Block Healthcare Accessibility Map

Interactive static web map: straight-line and road-network distances from 10 health facilities
to 41 Census 2011 village/town units, Churchu Block, Hazaribagh, Jharkhand.
Prepared for an ICMR-NIRTH multicentric study. GIS mapping and dashboard preparation: Ritesh Kumar.
No institutional endorsement or official boundary certification is implied. No participant data are included.

## Method (short)
- **Straight-line distance:** geodesic on the WGS 84 ellipsoid (pyproj), precomputed for all 41 x 10 pairs (`data/distances.json`). Cross-checked against UTM 45N planar distances (max difference 2.8 m).
- **Road distance and route:** shortest path along OpenStreetMap road vertices (`scripts/export_road_routes.py`). Each village and facility is snapped to the nearest point on the nearest road. The selected pair's route is drawn on the map (teal line; dotted lines are the short off-road connectors). Roads join only where they share a vertex, so nothing is connected across rivers or open ground. A route is shown only if the village point and the facility are each within 300 m of a road and a path exists; otherwise the dashboard shows "Road route unavailable". The connector from point to road is not counted. Rivers and terrain are not checked. Result: 261 of 410 pairs have a road route; 12 villages have none (snap gap above 300 m) and HWC Hendegarha has none (311 m from nearest road).
- **Bands** (0-5, >5-10, >10-15, >15 km) are exploratory analytical classes, not official standards.

## Data limitations
- Village polygons: Development Data Lab, via AIKosh, CC BY-NC-SA 4.0. Positional errors up to about 1 km may exist. The **Ango polygon (22.69 km2) is much larger than a third-party figure (about 7 km2)** and is kept as supplied; Ango results are indicative only.
- Village points are polygon-interior points (ArcGIS Feature To Point, Inside), not settlement centres. A point does not represent the whole polygon.
- Block outline is derived by merging the village polygons. Not a certified boundary. The BBBike outline is a user-drawn extract area, shown only as a reference.
- Facility coordinates are working coordinates, not independently verified.
- Roads: OpenStreetMap, unverified, unnamed, many tagged residential or track.
- No river or water-body layer is loaded.

## Folder
```
index.html  css/style.css  js/app.js  js/distance.js
data/            files the website loads
data_raw/        facilities.csv and validation reports (original GIS exports stay on your PC, not uploaded)
data/routes/     f0.json to f9.json, route lines per facility (loaded only when needed)
scripts/         01 facilities geojson, 02 inspect, 03 validate and clean, 04 straight-line, export_road_routes.py (road distances, routes, CSV)
```

## Export layers from ArcGIS Pro
Geoprocessing pane > **Features To JSON**: tick *Output to GeoJSON* and *Project to WGS 1984*. Save into `data_raw/` as
`churchu_village_boundaries.geojson`, `churchu_village_points.geojson`, `churchu_block_boundary.geojson`, `churchu_roads_final.geojson`.

## Run locally (Windows PowerShell, in the project folder)
```
pip install networkx
python -m http.server 8000
```
Open http://localhost:8000. Double-clicking index.html will not work (browser blocks data files).

## Update data later (PowerShell, in the project folder)
```
python scripts\03_validate_and_clean.py
python scripts\04_compute_distances.py
python scripts\export_road_routes.py
git add . ; git commit -m "Update data" ; git push
```
Edit `data_raw/facilities.csv` first and run `python scripts\01_make_facilities_geojson.py` if facilities change.

## Deploy on GitHub Pages
1. github.com > **New repository**, name `churchu-health-map`, **Public**, no README. Create.
2. In PowerShell, in the project folder:
```
git init
git add .
git commit -m "Churchu healthcare accessibility map"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/churchu-health-map.git
git push -u origin main
```
3. Repository **Settings > Pages > Build and deployment**: Source *Deploy from a branch*, Branch `main`, folder `/ (root)`, Save.
4. Wait 1-2 minutes. Site: `https://YOUR-USERNAME.github.io/churchu-health-map/`

## Troubleshooting
- Blank map or "Could not load data": use a web server, not file double-click; on GitHub check file names are lower case and paths match.
- 404 after enabling Pages: wait 2 minutes, confirm branch `main` and root folder.
- Old data after update: hard refresh with Ctrl+F5.
- `ModuleNotFoundError`: run `pip install geopandas networkx`.
- Road layer slow on phones: it loads only when ticked. Route lines load per facility, about 0.4 MB each.
- Basemap grey: needs internet; OSM tile usage policy applies to heavy traffic.

## Licences and credits
Code: MIT (`LICENSE`). Data: see `DATA-LICENSES.md`. Basemap and roads: (c) OpenStreetMap contributors.
