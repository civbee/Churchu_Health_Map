import csv
import json
from math import atan2, cos, radians, sin, sqrt
from pathlib import Path
import networkx as nx

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

# Exclude these facilities/villages (case-insensitive substring match)
EXCLUDE = set()

def is_excluded(name: str) -> bool:
    s = (name or "").strip().lower()
    return any(x in s for x in EXCLUDE)

def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371.0088
    p1, p2 = radians(lat1), radians(lat2)
    dp, dl = radians(lat2 - lat1), radians(lon2 - lon1)
    a = sin(dp / 2) ** 2 + cos(p1) * cos(p2) * sin(dl / 2) ** 2
    return 2 * R * atan2(sqrt(a), sqrt(1 - a))

def key_pt(lon, lat):
    return (round(float(lon), 5), round(float(lat), 5))

# 1. Load your existing coordinates (treated as true)
old_dist = json.loads((DATA / "distances.json").read_text(encoding="utf-8"))
villages = [v for v in old_dist["vil"] if not is_excluded(v[1])]      # [code, name, lat, lon]
facilities = [f for f in old_dist["fac"] if not is_excluded(f[1])]    # [id, name, type, lat, lon]

# 2. Build OSM road graph from data/roads_clean.geojson
roads_geo = json.loads((DATA / "roads_clean.geojson").read_text(encoding="utf-8"))
G = nx.Graph()
for feat in roads_geo.get("features", []):
    geom = feat.get("geometry") or {}
    gtype = geom.get("type")
    if gtype == "LineString":
        lines = [geom.get("coordinates", [])]
    elif gtype == "MultiLineString":
        lines = geom.get("coordinates", [])
    else:
        continue
    for line in lines:
        for i in range(len(line) - 1):
            lon1, lat1 = line[i][0], line[i][1]
            lon2, lat2 = line[i + 1][0], line[i + 1][1]
            u, v = key_pt(lon1, lat1), key_pt(lon2, lon2)
            if u == v:
                continue
            w = haversine_km(lat1, lon1, lat2, lon2)
            if G.has_edge(u, v):
                if w < G[u][v]["weight"]:
                    G[u][v]["weight"] = w
            else:
                G.add_edge(u, v, weight=w)

# Keep the largest connected component so every remaining pair can route cleanly
largest_cc = max(nx.connected_components(G), key=len)
G = G.subgraph(largest_cc).copy()
nodes = list(G.nodes)

def nearest_node(lat, lon):
    best_n, best_d = None, float("inf")
    for n in nodes:
        d = haversine_km(lat, lon, n[1], n[0])
        if d < best_d:
            best_d, best_n = d, n
    return best_n, best_d

v_snaps = [nearest_node(v[2], v[3]) for v in villages]
f_snaps = [nearest_node(f[3], f[4]) for f in facilities]

# 3. Compute both direct and road distances + polylines
direct_km = []
road_km = []
road_status = []
routes = {}
csv_rows = []

for vi, v in enumerate(villages):
    v_code, v_name, v_lat, v_lon = v[0], v[1], v[2], v[3]
    v_node, v_gap = v_snaps[vi]

    d_row, r_row, s_row = [], [], []
    for fi, f in enumerate(facilities):
        f_id, f_name, f_type, f_lat, f_lon = f[0], f[1], f[2], f[3], f[4]
        f_node, f_gap = f_snaps[fi]

        d = round(haversine_km(v_lat, v_lon, f_lat, f_lon), 3)
        d_row.append(d)

        try:
            length, path = nx.single_source_dijkstra(G, v_node, f_node, weight="weight")
            r = round(length + v_gap + f_gap, 3)
            r_row.append(r)
            s_row.append("ok")
            coords = [[round(v_lat, 5), round(v_lon, 5)]]
            coords.extend([[round(lat, 5), round(lon, 5)] for (lon, lat) in path])
            coords.append([round(f_lat, 5), round(f_lon, 5)])
            routes[f"{vi}_{fi}"] = coords
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            r = None
            r_row.append(None)
            s_row.append("unavailable")

        csv_rows.append([v_name, v_code, f_name, f_type, d, r if r is not None else "unavailable"])

    direct_km.append(d_row)
    road_km.append(r_row)
    road_status.append(s_row)

# 4. Write outputs
(DATA / "distances.json").write_text(
    json.dumps({"vil": villages, "fac": facilities, "km": direct_km}, separators=(",", ":")),
    encoding="utf-8",
)
(DATA / "road_distances.json").write_text(
    json.dumps({"vil": villages, "fac": facilities, "km": road_km, "status": road_status}, separators=(",", ":")),
    encoding="utf-8",
)
(DATA / "road_routes.json").write_text(
    json.dumps(routes, separators=(",", ":")),
    encoding="utf-8",
)

with (DATA / "village_facility_distances.csv").open("w", newline="", encoding="utf-8") as fp:
    w = csv.writer(fp)
    w.writerow(["Village Name", "Census Code", "Facility Name", "Facility Type", "Direct Distance (km)", "Road Distance (km)"])
    w.writerows(csv_rows)

print(f"Done: {len(villages)} villages x {len(facilities)} facilities = {len(csv_rows)} pairs.")
print(f"Wrote {len(routes)} road routes to data/road_routes.json and data/village_facility_distances.csv")
