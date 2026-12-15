# Map v2: clear Dallas/Fort Worth office submarket map

`index.html` is the finished interactive map (self-contained; published as a Claude artifact).
Whole metro only, hover for a name, click or dropdown to highlight one submarket in navy.

## What changed from v1 (`data/geo/*.geojson`)
- **Label holes filled.** v1 polygons had holes where the source image printed highway shields
  and submarket names. Only DFW Airport and Love Field remain as gaps.
- **Smooth shared borders.** The label raster is blurred per label (sigma 1.6 px), polygonized on
  pixel edges, simplified with mapshaper (weighted Visvalingam, topology kept) and corner-cut
  (Chaikin x2) per shared arc, so neighbours share one identical border.
- **Highways as quiet context.** Census TIGER 2024 limited-access roads; twin carriageways dropped
  whole; a freeway that stops being limited-access continues on its same-named road; near-miss
  junctions are joined and a line that leads nowhere is dropped. Every line ends at another
  highway or the edge of the map (the build prints `ends still open: []`).
- **Six callouts, no more** (desk rule): shields 35W, 35E, 635; labels Dallas, Fort Worth,
  DFW Airport. No submarket names on the map; the name shows on hover and in the caption.
- Style: land `#CBD5DD`, white 2px borders, highways `#93A1AD` 1px, selected navy `#042743`,
  hover teal `#0093AD`, Arial.

## Files
| File | What |
|---|---|
| `index.html` | the artifact page |
| `dfw_office_submarkets_smooth.geojson` | 20 smoothed polygons, same property names as v1 |
| `dfw_highways.json` | `roads` (polylines), `outline` (metro outline, airports filled) |
| `dfw_page_data.json` | exactly what the page embeds (`subs`, `roads`, `outline`, `call`) |
| `dashboard_reference/` | the Enterprise dashboard's current `map-code.js` and boundary file |

## Rebuild (scripts in `scripts/submarket_boundaries/v2/`, run from a scratch folder)
`fill.py` -> `smooth.py` -> `npx mapshaper ... -simplify weighted interval=2.2 keep-shapes` ->
`finish.py` -> `roads.py` (named roads, for shield snapping) + `roads2.py` (final network) ->
`pagedata.py` -> `cat head.html dfw_page_data.json tail.html > index.html` -> `shot.js`.
Paths at the top of each script point at a scratch folder and the TIGER shapefile
(`tl_2024_48_prisecroads.zip`, www2.census.gov); adjust before rerunning.

## Not done yet
- Houston with the same treatment.
- Porting this drawing into the dashboard's `mapSvg` block (`dashboard_reference/map-code.js`)
  and a replacement `submarket-boundaries.json` keyed `metro|submarket`.
- Outlines are still traced from the MarketBeat image (about 150-300 m); Research's shapefile
  is the exact fix.
