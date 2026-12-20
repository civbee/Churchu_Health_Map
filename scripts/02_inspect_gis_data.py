"""Phase 1 - Step B: inspect exported GIS files. READ ONLY. Changes nothing.
Run from the project folder:  python scripts/02_inspect_gis_data.py

Looks in data_raw/ for these files (.geojson, .json or .shp):
  churchu_village_boundaries   churchu_village_points   churchu_block_boundary
  facilities.csv
  optional: churchu_roads*  (any file starting with churchu_roads)
Writes: data_raw/inspection_report.txt   (copy of what is printed)
"""
import glob, os, sys, io

try:
    import geopandas as gpd
    import pandas as pd
except ImportError:
    sys.exit("geopandas missing. In PowerShell run:  pip install geopandas")

RAW = "data_raw"
EXT = (".geojson", ".json", ".shp")
buf = io.StringIO()

def say(*a):
    s = " ".join(str(x) for x in a)
    print(s); buf.write(s + "\n")

def find(stem):
    hits = []
    for e in EXT:
        hits += glob.glob(os.path.join(RAW, stem + "*" + e))
    return sorted(hits)

def load(stem, required=True):
    hits = find(stem)
    if not hits:
        say(f"[{'MISSING' if required else 'not found'}] {stem}")
        return None, None
    path = hits[0]
    if len(hits) > 1:
        say(f"[note] several matches for {stem}; using {os.path.basename(path)}")
    return gpd.read_file(path), path

def basic(name, gdf, path):
    say("\n" + "=" * 60)
    say(f"{name}: {os.path.basename(path)}")
    say("=" * 60)
    say("Feature count   :", len(gdf))
    say("CRS             :", gdf.crs if gdf.crs else "NONE (undefined!)")
    say("Geometry types  :", dict(gdf.geom_type.value_counts()))
    say("Fields          :", [c for c in gdf.columns if c != "geometry"])
    say("Empty geometries:", int(gdf.geometry.is_empty.sum() + gdf.geometry.isna().sum()))
    inv = gdf[~gdf.geometry.is_valid & ~gdf.geometry.isna()]
    say("Invalid geoms   :", len(inv))
    if len(inv):
        from shapely.validation import explain_validity
        for i, g in inv.geometry.items():
            say(f"   row {i}: {explain_validity(g)}")
    b = gdf.total_bounds
    say("Bounds (x/y min,max):", [round(float(v), 6) for v in b])

# ---------- village polygons ----------
polys, ppath = load("churchu_village_boundaries")
if polys is not None:
    basic("VILLAGE POLYGONS", polys, ppath)
    say("Expected count: 41")
    if "pc11_tv_id" in polys.columns:
        dup = polys[polys["pc11_tv_id"].duplicated(keep=False)]
        say("Duplicate pc11_tv_id:", len(dup))
        if len(dup): say(dup[["pc11_tv_id", "tv_name"]].to_string())
    if "tv_name" in polys.columns:
        miss = polys[polys["tv_name"].isna() | (polys["tv_name"].astype(str).str.strip() == "")]
        say("Missing tv_name    :", len(miss))
        d2 = polys[polys["tv_name"].duplicated(keep=False)]
        say("Duplicate tv_name  :", len(d2))
        if len(d2): say(d2[["pc11_tv_id", "tv_name"]].to_string())
    for col in ("pc11_s_id", "pc11_d_id", "pc11_sd_id"):
        if col in polys.columns:
            say(f"{col} unique values:", sorted(polys[col].astype(str).unique()))
    # overlaps (measured in projected CRS)
    try:
        pp = polys.to_crs(32645)
        ov = 0
        sidx = pp.sindex
        for i, g in enumerate(pp.geometry):
            for j in sidx.query(g, predicate="intersects"):
                if j > i and g.intersection(pp.geometry.iloc[j]).area > 1.0:  # > 1 m2
                    ov += 1
        say("Overlapping polygon pairs (>1 m2):", ov)
        say("Total polygon area (km2):", round(pp.area.sum() / 1e6, 2))
    except Exception as e:
        say("[overlap check skipped]", e)

# ---------- village points ----------
pts, ptpath = load("churchu_village_points")
if pts is not None:
    basic("VILLAGE POINTS", pts, ptpath)
    say("Expected count: 41")
    if polys is not None and "pc11_tv_id" in pts.columns and "pc11_tv_id" in polys.columns:
        a, b = set(pts["pc11_tv_id"].astype(str)), set(polys["pc11_tv_id"].astype(str))
        say("Codes in points but not polygons:", sorted(a - b))
        say("Codes in polygons but not points:", sorted(b - a))
        # is each point inside its own polygon?
        pj = pts.to_crs(polys.crs) if pts.crs != polys.crs else pts
        pm = polys.set_index(polys["pc11_tv_id"].astype(str)).geometry
        bad = []
        for _, r in pj.iterrows():
            k = str(r["pc11_tv_id"])
            if k in pm.index and not pm.loc[k].buffer(0).covers(r.geometry):
                bad.append(k)
        say("Points NOT inside their own polygon:", bad if bad else "none")

# ---------- block boundary ----------
blk, bpath = load("churchu_block_boundary")
if blk is not None:
    basic("BLOCK BOUNDARY", blk, bpath)
    if polys is not None:
        try:
            bb = blk.to_crs(32645).geometry.union_all() if hasattr(blk.geometry, "union_all") else blk.to_crs(32645).geometry.unary_union
            pu = polys.to_crs(32645).geometry
            pu = pu.union_all() if hasattr(pu, "union_all") else pu.unary_union
            say("Block area (km2)          :", round(bb.area / 1e6, 2))
            say("Village-union area (km2)  :", round(pu.area / 1e6, 2))
            say("Village area outside block (km2):", round(pu.difference(bb).area / 1e6, 3))
            say("Block area not in villages (km2):", round(bb.difference(pu).area / 1e6, 3))
        except Exception as e:
            say("[block comparison skipped]", e)

# ---------- facilities ----------
fpath = os.path.join(RAW, "facilities.csv")
say("\n" + "=" * 60 + "\nFACILITIES: facilities.csv\n" + "=" * 60)
if not os.path.exists(fpath):
    say("[MISSING] data_raw/facilities.csv")
else:
    fdf = pd.read_csv(fpath, encoding="utf-8-sig")
    say("Rows:", len(fdf), "(expected 10)")
    say("By type:", dict(fdf["facility_type"].value_counts()), "(expected CHC 1, PHC 3, HWC 6)")
    say("Duplicate names :", int(fdf["facility_name"].duplicated().sum()))
    say("Duplicate coords:", int(fdf.duplicated(["lat", "lon"]).sum()))
    say("Status values   :", sorted(fdf["status"].unique()))
    fg = gpd.GeoDataFrame(fdf, geometry=gpd.points_from_xy(fdf["lon"], fdf["lat"]), crs=4326)
    if blk is not None:
        bu = blk.to_crs(4326).geometry
        bu = bu.union_all() if hasattr(bu, "union_all") else bu.unary_union
        bproj = blk.to_crs(32645).geometry
        bproj = bproj.union_all() if hasattr(bproj, "union_all") else bproj.unary_union
        for _, r in fg.iterrows():
            inside = bu.covers(r.geometry)
            dist = 0.0 if inside else gpd.GeoSeries([r.geometry], crs=4326).to_crs(32645).iloc[0].distance(bproj)
            say(f"  {r['facility_name']:<16} inside block: {inside!s:<5}"
                + ("" if inside else f"  (outside by {dist:.0f} m)"))
    else:
        say("[block boundary missing, inside-block check skipped]")

# ---------- roads ----------
rhits = find("churchu_roads")
say("\n" + "=" * 60 + "\nROADS\n" + "=" * 60)
if not rhits:
    say("No roads file found (optional at Phase 1).")
else:
    for rp in rhits:
        r = gpd.read_file(rp)
        basic("ROAD LAYER", r, rp)
        try:
            rl = r.to_crs(32645)
            say("Total length (km):", round(float(rl.length.sum()) / 1000, 1))
            say("Segments shorter than 1 m:", int((rl.length < 1).sum()))
        except Exception as e:
            say("[length check skipped]", e)

say("\nDONE. Nothing in data_raw/ was modified.")
with open(os.path.join(RAW, "inspection_report.txt"), "w", encoding="utf-8") as f:
    f.write(buf.getvalue())
