"""Phase 4: precompute geodesic distances, every village point to every facility.
Run from project folder:  python scripts/04_compute_distances.py
Reads : data/village_points.geojson, data/facilities.geojson
Writes: data/distances.json   (km, WGS 84 ellipsoid geodesic via pyproj.Geod)
"""
import json, geopandas as gpd, numpy as np
from pyproj import Geod
v = gpd.read_file("data/village_points.geojson").sort_values("census_code").reset_index(drop=True)
f = gpd.read_file("data/facilities.geojson").sort_values("facility_id").reset_index(drop=True)
g = Geod(ellps="WGS84")
km = [[round(g.inv(p.x, p.y, q.x, q.y)[2] / 1000, 3) for q in f.geometry] for p in v.geometry]
# cross-check against planar UTM 45N distances (independent method)
vu, fu = v.to_crs(32645), f.to_crs(32645)
diff = max(abs(km[i][j] * 1000 - vu.geometry[i].distance(fu.geometry[j])) for i in range(len(v)) for j in range(len(f)))
out = {"method": "WGS 84 ellipsoid geodesic (pyproj.Geod), straight line, kilometres",
       "vil": [[r.census_code, r.village_name, round(r.geometry.y, 6), round(r.geometry.x, 6)] for r in v.itertuples()],
       "fac": [[int(r.facility_id), r.facility_name, r.facility_type, round(r.geometry.y, 6), round(r.geometry.x, 6)] for r in f.itertuples()],
       "km": km}
json.dump(out, open("data/distances.json", "w"), separators=(",", ":"))
print(f"{len(v)} villages x {len(f)} facilities = {len(v)*len(f)} distances. Max |geodesic - UTM45N| = {diff:.2f} m")
print("min/max km:", np.min(km), np.max(km))
