"""Phase 7: road-network distances, village point to facility. Strict rules, no invented routes.
Run from project folder:  python scripts/05_road_distances.py
Needs: geopandas, networkx, shapely 2
Reads : data/roads_clean.geojson, data/distances.json
Writes: data/road_distances.json
Method: graph from OSM road vertices (lines join ONLY where they share a vertex, so roads never
connect across rivers/other roads by themselves). Each point is snapped to the nearest point on the
nearest road segment. A route is shown ONLY if both snap gaps <= GAP_OK_M and a path exists.
Otherwise status is not 'ok' and the dashboard shows 'Road route unavailable'.
Distance = along-road length between the two snapped points; the off-road connector is NOT included.
"""
import json, geopandas as gpd, networkx as nx, numpy as np
from shapely.geometry import Point, LineString
from shapely.strtree import STRtree
UTM, GAP_OK_M, TOL = 32645, 300.0, 1.0     # change GAP_OK_M to loosen/tighten the rule

D = json.load(open("data/distances.json"))
roads = gpd.read_file("data/roads_clean.geojson").to_crs(UTM)
key = lambda x, y: (round(x / TOL), round(y / TOL))
edges, G = [], nx.Graph()
for g in roads.geometry:
    for part in (g.geoms if g.geom_type == "MultiLineString" else [g]):
        c = list(part.coords)
        for a, b in zip(c[:-1], c[1:]):
            ka, kb = key(*a[:2]), key(*b[:2])
            if ka == kb: continue
            ln = LineString([a[:2], b[:2]]); i = len(edges); edges.append((ka, kb, ln))
            if not G.has_edge(ka, kb) or G[ka][kb]["w"] > ln.length:
                G.add_edge(ka, kb, w=ln.length, idx=i)
tree = STRtree([e[2] for e in edges])

def utm(rows, lat, lon):
    s = gpd.GeoSeries([Point(r[lon], r[lat]) for r in rows], crs=4326).to_crs(UTM)
    return list(s)
vp = utm(D["vil"], 2, 3); fp = utm(D["fac"], 3, 4)
named = [(("V", i), p) for i, p in enumerate(vp)] + [(("F", j), p) for j, p in enumerate(fp)]
gap, onedge = {}, {}
for nm, p in named:
    i = int(tree.nearest(p)); ln = edges[i][2]; t = ln.project(p)
    gap[nm] = ln.distance(p); onedge.setdefault(i, []).append((t, nm))
for i, pts in onedge.items():                       # split edges, chain points in order along the edge
    ka, kb, ln = edges[i]; pts.sort()
    if G.has_edge(ka, kb) and G[ka][kb]["idx"] == i: G.remove_edge(ka, kb)
    prev, pt = ka, 0.0
    for t, nm in pts:
        G.add_edge(prev, nm, w=t - pt); prev, pt = nm, t
    G.add_edge(prev, kb, w=ln.length - pt)

nv, nf = len(vp), len(fp)
km = [[None] * nf for _ in range(nv)]; st = [[""] * nf for _ in range(nv)]
for j in range(nf):
    dist = nx.single_source_dijkstra_path_length(G, ("F", j), weight="w")
    for i in range(nv):
        if gap[("V", i)] > GAP_OK_M: st[i][j] = "village_gap"
        elif gap[("F", j)] > GAP_OK_M: st[i][j] = "facility_gap"
        elif ("V", i) not in dist: st[i][j] = "no_path"
        else: km[i][j] = round(dist[("V", i)] / 1000, 3); st[i][j] = "ok"
out = {"method": "Shortest path along OSM road vertices (NetworkX Dijkstra), UTM 45N metres; connector from point to road excluded",
       "gap_ok_m": GAP_OK_M, "vil_gap_m": [round(gap[("V", i)]) for i in range(nv)],
       "fac_gap_m": [round(gap[("F", j)]) for j in range(nf)], "km": km, "status": st}
json.dump(out, open("data/road_distances.json", "w"), separators=(",", ":"))

flat = [s for r in st for s in r]
print("pairs:", len(flat), {s: flat.count(s) for s in sorted(set(flat))})
print("facility gaps (m):", dict(zip([f[1] for f in D["fac"]], out["fac_gap_m"])))
bad = [D["vil"][i][1] for i in range(nv) if gap[("V", i)] > GAP_OK_M]
print(f"villages with NO road route (gap > {GAP_OK_M:.0f} m): {len(bad)} ->", bad)
ok = [(i, j) for i in range(nv) for j in range(nf) if km[i][j] is not None]
r = np.array([km[i][j] / max(D["km"][i][j], 0.01) for i, j in ok if D["km"][i][j] > 0.5])
print("road/straight ratio (ok pairs, straight>0.5km): median %.2f  p95 %.2f  max %.2f" % (np.median(r), np.percentile(r, 95), r.max()))
short = [(D["vil"][i][1], D["fac"][j][1], km[i][j], D["km"][i][j]) for i, j in ok
         if km[i][j] < D["km"][i][j] - (gap[("V", i)] + gap[("F", j)]) / 1000 - 0.05]
print("road shorter than straight-line beyond snap tolerance (should be 0):", len(short), short[:5])
long_ = [(D["vil"][i][1], D["fac"][j][1], km[i][j], D["km"][i][j]) for i, j in ok if D["km"][i][j] > 0.5 and km[i][j] / D["km"][i][j] > 2.5]
print("pairs with detour ratio > 2.5 (check):", len(long_))
