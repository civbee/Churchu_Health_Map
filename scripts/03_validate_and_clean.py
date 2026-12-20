"""Phase 2: validate and make cleaned working copies. Originals in data_raw/ are NEVER changed.
Run from project folder:  python scripts/03_validate_and_clean.py
Needs: geopandas, networkx   (pip install geopandas networkx)

Reads  data_raw/: churchu_village_boundaries.geojson, churchu_village_points.geojson,
                  churchu_block_boundary.geojson, churchu_roads_final.geojson, facilities.csv
Writes data/:     villages.geojson, village_points.geojson, facilities.geojson,
                  churchu_boundary_derived.geojson, bbbike_reference_outline.geojson,
                  roads_clean.geojson
       data_raw/: validation_summary.json, validation_summary.md
Working CRS for measurement: EPSG:32645 (WGS 84 / UTM zone 45N). Web files: EPSG:4326.
"""
import json, os, re, sys
import geopandas as gpd, pandas as pd, networkx as nx
from shapely.geometry import Point

RAW, OUT, UTM = "data_raw", "data", 32645
SNAP_TOL_M = 1.0          # vertices closer than this are treated as the same junction
os.makedirs(OUT, exist_ok=True)
S = {}                     # summary dict
def uu(s):  # union of a GeoSeries, works on old and new geopandas
    return s.union_all() if hasattr(s, "union_all") else s.unary_union

# ---------- load ----------
vil = gpd.read_file(f"{RAW}/churchu_village_boundaries.geojson")
pts = gpd.read_file(f"{RAW}/churchu_village_points.geojson")
blk = gpd.read_file(f"{RAW}/churchu_block_boundary.geojson")
rds = gpd.read_file(f"{RAW}/churchu_roads_final.geojson")
fac = pd.read_csv(f"{RAW}/facilities.csv", encoding="utf-8-sig")
fac = gpd.GeoDataFrame(fac, geometry=gpd.points_from_xy(fac.lon, fac.lat), crs=4326)

# ---------- villages: checks + clean copy ----------
S["villages"] = {"count": len(vil), "invalid_before": int((~vil.geometry.is_valid).sum())}
vil["geometry"] = vil.geometry.make_valid() if S["villages"]["invalid_before"] else vil.geometry
vu = vil.to_crs(UTM)
vil_c = gpd.GeoDataFrame({
    "census_code": vil["pc11_tv_id"].astype(str),
    "village_name": vil["tv_name"].astype(str).str.strip(),
    "state_code": vil["pc11_s_id"].astype(str), "district_code": vil["pc11_d_id"].astype(str),
    "subdistrict_code": vil["pc11_sd_id"].astype(str),
    "unit_type": ["Census Town" if n.strip().lower().startswith("charhi") else "Village" for n in vil["tv_name"]],
    "area_km2": (vu.area / 1e6).round(3)}, geometry=vil.geometry, crs=4326)
assert vil_c.census_code.is_unique and vil_c.village_name.notna().all()

# ---------- points ----------
pts["census_code"] = pts["pc11_tv_id"].astype(str)
pts_c = pts.merge(vil_c[["census_code", "village_name", "state_code", "district_code", "subdistrict_code"]],
                  on="census_code", how="left", suffixes=("_src", ""))
pts_c = gpd.GeoDataFrame(pts_c[["census_code", "village_name", "state_code", "district_code", "subdistrict_code"]],
                         geometry=pts.geometry.values, crs=4326)
pts_c["lat"] = pts_c.geometry.y.round(6); pts_c["lon"] = pts_c.geometry.x.round(6)
pts_c["point_type"] = "representative_polygon_point (Feature To Point, Inside)"
pm = vil_c.set_index("census_code").geometry
inside = [pm[c].covers(g) for c, g in zip(pts_c.census_code, pts_c.geometry)]
S["points"] = {"count": len(pts_c), "all_inside_own_polygon": bool(all(inside)),
               "codes_match_polygons": set(pts_c.census_code) == set(vil_c.census_code)}
# distance of representative point from polygon centroid (info only)
pu, vcu = pts_c.to_crs(UTM), vil_c.to_crs(UTM)
cen = dict(zip(vcu.census_code, vcu.geometry.centroid))
pts_c["dist_to_polygon_centroid_km"] = [round(g.distance(cen[c]) / 1000, 2) for c, g in zip(pu.census_code, pu.geometry)]

# ---------- block outline: BBBike drawn polygon kept ONLY as reference; derived outline from villages ----------
derived = uu(vu.geometry)
derived_gdf = gpd.GeoDataFrame({"name": ["Churchu block (derived from 41 village polygons)"],
    "status": ["derived outline, not a certified boundary"]}, geometry=[derived], crs=UTM).to_crs(4326)
bb = blk.to_crs(UTM).geometry
bbu = uu(bb)
ref_gdf = gpd.GeoDataFrame({"name": ["BBBike extract outline (user-drawn)"],
    "status": ["reference only, not an administrative boundary"]}, geometry=[bbu], crs=UTM).to_crs(4326)
vu["pct_outside_ref"] = [100 * g.difference(bbu).area / g.area for g in vu.geometry]
S["boundary"] = {"derived_area_km2": round(derived.area / 1e6, 2), "bbbike_ref_area_km2": round(bbu.area / 1e6, 2),
    "villages_over_5pct_outside_ref": vu.loc[vu.pct_outside_ref > 5, "tv_name"].tolist()}
vil_c["pct_outside_bbbike_ref"] = vu.pct_outside_ref.round(1).values

# ---------- facilities ----------
fu = fac.to_crs(UTM)
fac_c = gpd.GeoDataFrame(fac[["facility_id", "facility_name", "facility_type", "lat", "lon", "status"]],
                         geometry=fac.geometry, crs=4326)
fvillage = []
for g in fu.geometry:
    hit = vu[vu.geometry.covers(g)]
    fvillage.append(hit.tv_name.iloc[0] if len(hit) else None)
fac_c["located_in_village_polygon"] = fvillage
S["facilities"] = {"count": len(fac_c), "by_type": fac_c.facility_type.value_counts().to_dict(),
    "inside_derived_outline": [bool(derived.covers(g)) for g in fu.geometry].count(True),
    "not_inside_any_village_polygon": [n for n, v in zip(fac_c.facility_name, fvillage) if v is None]}

# ---------- roads ----------
def tags(s):
    return dict(re.findall(r'"([^"]+)"=>"([^"]*)"', s)) if isinstance(s, str) else {}
tg = rds["other_tags"].apply(tags)
rds["bridge"] = tg.apply(lambda d: d.get("bridge")); rds["tunnel"] = tg.apply(lambda d: d.get("tunnel"))
rds["ref"] = tg.apply(lambda d: d.get("ref")); rds["surface"] = tg.apply(lambda d: d.get("surface"))
rds["oneway"] = tg.apply(lambda d: d.get("oneway"))
S["roads"] = {"segments": len(rds), "highway_counts": rds.highway.value_counts(dropna=False).to_dict(),
              "bridge_segments": int(rds.bridge.notna().sum()), "tunnel_segments": int(rds.tunnel.notna().sum()),
              "named_segments": int(rds["name"].notna().sum()), "surface_tagged": int(rds.surface.notna().sum())}
ru = rds.to_crs(UTM).explode(index_parts=False).reset_index(drop=True)
ru["seg_id"] = ru.index
S["roads"]["linestrings_after_explode"] = len(ru)
S["roads"]["total_length_km"] = round(ru.length.sum() / 1000, 1)

# graph: nodes = vertices rounded to SNAP_TOL_M. Lines only join where they share a vertex.
def key(x, y): return (round(x / SNAP_TOL_M), round(y / SNAP_TOL_M))
G = nx.Graph()
for sid, g in zip(ru.seg_id, ru.geometry):
    c = list(g.coords)
    for a, b in zip(c[:-1], c[1:]):
        ka, kb = key(*a[:2]), key(*b[:2])
        if ka != kb:
            G.add_edge(ka, kb, w=Point(a).distance(Point(b)), seg=sid)
comps = sorted(nx.connected_components(G), key=len, reverse=True)
comp_of = {n: i for i, c in enumerate(comps) for n in c}
seg_comp = {}
for u, v, d in G.edges(data=True): seg_comp[d["seg"]] = comp_of[u]
ru["component"] = ru.seg_id.map(seg_comp)
ru["len_m"] = ru.geometry.length
clen = ru.groupby("component")["len_m"].sum() / 1000
S["roads"]["components"] = len(comps)
S["roads"]["component_lengths_km"] = [round(float(x), 2) for x in clen.sort_values(ascending=False).values]
S["roads"]["main_component_share_pct"] = round(100 * float(clen.max() / clen.sum()), 1)
main = int(clen.idxmax())

def snap(points_u, names):
    """Nearest road segment per point; report gap (m) and component."""
    rows, sidx = [], ru.sindex
    for n, g in zip(names, points_u):
        i = sidx.nearest(g, return_all=False)[1][0]
        seg = ru.iloc[i]
        rows.append({"name": n, "snap_gap_m": round(g.distance(seg.geometry), 1),
                     "highway": seg.highway, "component": int(seg.component), "in_main_component": int(seg.component) == main})
    return pd.DataFrame(rows)
sv = snap(pu.geometry, pts_c.village_name); sf = snap(fu.geometry, fac_c.facility_name)
pts_c["road_snap_gap_m"] = sv.snap_gap_m.values; pts_c["road_component_main"] = sv.in_main_component.values
fac_c["road_snap_gap_m"] = sf.snap_gap_m.values; fac_c["road_component_main"] = sf.in_main_component.values
def gaps(df):
    return {"max_m": float(df.snap_gap_m.max()), "median_m": float(df.snap_gap_m.median()),
            "over_100m": df.loc[df.snap_gap_m > 100, ["name", "snap_gap_m"]].values.tolist(),
            "over_500m": df.loc[df.snap_gap_m > 500, ["name", "snap_gap_m"]].values.tolist(),
            "not_in_main_component": df.loc[~df.in_main_component, "name"].tolist()}
S["village_to_road"] = gaps(sv); S["facility_to_road"] = gaps(sf)
S["route_ready_note"] = ("Routing is NOT yet approved. Village points with large snap gaps or outside the main "
                         "component must show 'Road route unavailable' unless checked on the ground or imagery.")

# ---------- write cleaned copies ----------
vil_c.to_file(f"{OUT}/villages.geojson", driver="GeoJSON")
pts_c.to_file(f"{OUT}/village_points.geojson", driver="GeoJSON")
fac_c.to_file(f"{OUT}/facilities.geojson", driver="GeoJSON")
derived_gdf.to_file(f"{OUT}/churchu_boundary_derived.geojson", driver="GeoJSON")
ref_gdf.to_file(f"{OUT}/bbbike_reference_outline.geojson", driver="GeoJSON")
rc = ru[["seg_id", "highway", "bridge", "tunnel", "ref", "surface", "component", "geometry"]].to_crs(4326).copy()
# NOTE: no simplification. Simplifying would delete junction vertices and break road connectivity.
rc.to_file(f"{OUT}/roads_clean.geojson", driver="GeoJSON")

json.dump(S, open(f"{RAW}/validation_summary.json", "w"), indent=2, default=str)
md = ["# Validation summary (Phase 2)", "", "```json", json.dumps(S, indent=2, default=str), "```"]
open(f"{RAW}/validation_summary.md", "w", encoding="utf-8").write("\n".join(md))
print(json.dumps(S, indent=2, default=str))
print("\nDONE. Cleaned files in data/. Originals in data_raw/ unchanged.")
