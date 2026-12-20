"""Phase 1 - Step A: build facilities.geojson from facilities.csv.
Run from the project folder:  python scripts/01_make_facilities_geojson.py
Reads : data_raw/facilities.csv   (never modified)
Writes: data/facilities.geojson   (WGS 84, EPSG:4326)
"""
import csv, json, os, sys

SRC = os.path.join("data_raw", "facilities.csv")
OUT = os.path.join("data", "facilities.geojson")
EXPECTED = {"CHC": 1, "PHC": 3, "HWC": 6}

if not os.path.exists(SRC):
    sys.exit(f"ERROR: {SRC} not found. Run this from the churchu-health-map folder.")

features, counts = [], {}
with open(SRC, newline="", encoding="utf-8-sig") as f:
    for row in csv.DictReader(f):
        lat, lon = float(row["lat"]), float(row["lon"])
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            sys.exit(f"ERROR: bad coordinates for {row['facility_name']}")
        t = row["facility_type"].strip().upper()
        counts[t] = counts.get(t, 0) + 1
        features.append({
            "type": "Feature",
            "properties": {
                "facility_id": int(row["facility_id"]),
                "facility_name": row["facility_name"].strip(),
                "facility_type": t,
                "status": row["status"].strip(),
            },
            "geometry": {"type": "Point", "coordinates": [lon, lat]},  # GeoJSON = lon, lat
        })

os.makedirs("data", exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump({"type": "FeatureCollection", "features": features}, f, indent=2)

print(f"Wrote {OUT}: {len(features)} facilities, by type: {counts}")
if counts != EXPECTED:
    print(f"WARNING: expected {EXPECTED}, got {counts}")
