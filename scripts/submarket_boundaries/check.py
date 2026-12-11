import json, sys
from shapely.geometry import shape, Point
from pyproj import Geod
fc = json.load(open(sys.argv[1])); geod = Geod(ellps="WGS84")
G = [(f["properties"]["submarket"], shape(f["geometry"])) for f in fc["features"]]
for n, g in G:
    print(f"{n:28s} valid={g.is_valid} parts={len(getattr(g,'geoms',[g]))} area_sqmi={abs(geod.geometry_area_perimeter(g)[0])/2.59e6:7.1f}")
for nm, lat, lon, exp in json.loads(sys.argv[2]):
    hit = [n for n, g in G if g.contains(Point(lon, lat))]
    print(("OK  " if exp in hit else "MISS"), nm, "->", hit, "expected", exp)
