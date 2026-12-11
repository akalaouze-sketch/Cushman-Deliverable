"""Add notes/bbox to the traced layers and write the three GeoJSON files in data/geo/."""
import json, sys
from shapely.geometry import shape
W, R = sys.argv[1], sys.argv[2]   # scratch folder holding the build output, data/geo folder
NOTES = {
 "Dallas CBD": "Map draws one Dallas CBD; the stats table splits it into CBD Core, Arts District and West End.",
 "West Love Field": "Same shade as Uptown/Turtle Creek on the map; the line between them follows I-35E, where the map's line runs.",
 "Uptown/Turtle Creek": "Same shade as West Love Field on the map; the line between them follows I-35E, where the map's line runs.",
 "Kingwood/Humble": "Drawn on the Q3 2026 map but has no row in the Q3 2026 market statistics table.",
 "West Belt": "Drawn on the map as a translucent band over Far Northwest / North Loop; here it is cut out of both so polygons do not overlap.",
}
out = []
for f in ("dfw_office_submarkets.geojson", "houston_office_submarkets.geojson"):
    fc = json.load(open(f"{W}/{f}"))
    for ft in fc["features"]:
        p = ft["properties"]; p["source_period"] = "Q3 2026"
        if p["submarket"] == "CBD Core": p["submarket"] = "Dallas CBD"
        if p["submarket"] in NOTES: p["note"] = NOTES[p["submarket"]]
        p["bbox"] = [round(v, 5) for v in shape(ft["geometry"]).bounds]
    json.dump(fc, open(f"{R}/{f}", "w"), separators=(",", ":")); out += fc["features"]
json.dump({"type": "FeatureCollection", "features": out}, open(f"{R}/texas_office_submarkets.geojson", "w"), separators=(",", ":"))
print("wrote", len(out), "features")
