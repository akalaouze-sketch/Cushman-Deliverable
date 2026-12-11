# Office submarket boundaries (C&W MarketBeat geography)

GeoJSON polygons (WGS84 lon/lat, EPSG:4326) for Cushman & Wakefield's office submarkets, one
feature per submarket, ready for Leaflet / Mapbox / deck.gl / Shapely.

| File | Contents |
|---|---|
| `dfw_office_submarkets.geojson` | Dallas/Fort Worth, 20 polygons |
| `houston_office_submarkets.geojson` | Houston, 19 polygons |
| `texas_office_submarkets.geojson` | both, one FeatureCollection |

Each feature carries `market`, `sector`, `submarket` (map name), `marketbeat_submarkets`
(the stats-table row(s) it covers), `source`, `source_period`, `bbox`, `approx_accuracy_m`,
and a `note` where something needs a human eye.

## Where the lines come from

Traced from the "Office Submarkets" map raster on page 4 of each Q3 2026 MarketBeat PDF
(C&W public site, content API). C&W does not publish the GIS files.

1. **Georeference.** The map is a north-up Web Mercator basemap export. Its scale and offset
   were fit by matching the map's highway lines to Census TIGER 2024 interstates
   (`georef.py`); the TIGER overlay lands on the map's highways across the whole frame.
   Result: ~54 m per pixel (DFW), ~57 m (Houston).
2. **Segment.** Each map region is a flat teal shade. Pixels were classed by shade, split into
   connected patches (roads and labels break them), and every patch was assigned to a
   submarket by hand (`pieces.py`, `build_dfw.py`, `build_hou.py`). Road and label gaps were
   filled from the neighbouring region.
3. **Vectorize** to polygons, simplified ~80 m, projected to lon/lat (`vectorize.py`).

## Accuracy, honestly

- A boundary is good to roughly **150-300 m**: the source is a 1980 px image and the drawn
  lines are themselves several pixels wide. Fine for a dropdown highlight; not for deciding
  which submarket a building sitting on a boundary road belongs to.
- Spot check (`check.py`): 19 of 23 DFW and 19 of 21 Houston landmarks fell where expected.
  Every miss was within ~300 m of a boundary road or was my expectation being wrong (Houston's
  CityCentre and Memorial City are inside Beltway 8, so Katy Freeway East is right).
- **Same-shade neighbours.** West Love Field and Uptown/Turtle Creek are the same pale shade;
  the split is I-35E, which is where the map's line runs.
- **Dallas CBD** is one region on the map; the stats table splits it into CBD Core, Arts
  District and West End. No sub-boundaries are drawn, so none are invented.
- **Houston West Belt** is drawn as a translucent band over Far Northwest and North Loop; it is
  cut out of both here so no polygons overlap. **Kingwood/Humble** is on the map but not in the
  Q3 stats table.
- **Edges of the frame.** Outer submarkets (North Fort Worth, East/Southeast, etc.) stop where
  C&W's shading stops, which in places is the map frame, not a real boundary. DFW and Love
  Field airports are left as gaps, as on the map.
- **Austin** is not here: the Q3 2026 Austin office MarketBeat has no submarket map.

## The exact version

C&W Research maintains the real shapefiles. For the true lines, ask the market's research
contact (on page 4 of each MarketBeat) for the office submarket shapefile or KML, then drop
those polygons in under the same property names.

## Telling another Claude how to use these

> Load `texas_office_submarkets.geojson`. Each feature is one Cushman & Wakefield office
> submarket; `properties.market` is the metro and `properties.submarket` is the dropdown
> label. When the user picks a submarket, highlight that feature and fit the map to its
> `properties.bbox` ([minLon, minLat, maxLon, maxLat]). Join stats on
> `properties.marketbeat_submarkets` (a list; Dallas CBD covers three table rows).

## Rebuild

Scripts are in `scripts/submarket_boundaries/` and were run from a scratch folder; adjust the
paths at the top of each before rerunning. Order: `georef.py` -> `pieces.py` -> `build_*.py` -> `package.py`
-> `check.py`. TIGER roads: `tl_2024_48_prisecroads.zip` from www2.census.gov.
