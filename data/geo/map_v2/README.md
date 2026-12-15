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

## v3.1: two overviews (current `index.html`)
- Dropdown: `Dallas/Fort Worth overview` (default, all 20 submarkets), `Dallas market overview`, then the
  13 Dallas submarkets in HPI order plus Mid Cities, then Southwest Dallas and the Fort Worth submarkets.
- `Dallas market overview` is the default and first option; the CBD is pinned 65.5% across and 91.5% down the frame, as on the HPI map, which puts the bottom edge at about I-30;
- On a submarket page, an airport in frame (DFW Airport, Love Field) is filled cream and labelled; the overviews leave airports plain.
- Dallas view: the 13 Dallas submarkets are
  coloured and outlined, everything else is grey with grey highways. Dallas submarket pages zoom
  inside this map and go back to it; the other seven zoom inside the DFW map.
- Zoom: every submarket fills about 60% of the frame, held between 1.35x and 3.6x of the Dallas view.
- Labels sit inside the submarket at the spot nearest its middle that is clear of highways; a
  submarket too small for its label gets the box beside it with a leader. No PGBT shield.
- Selected: navy, white outline, the rest at half strength.
- 10 blues, exactly two submarkets per shade, assigned by simulated annealing on (colour likeness x closeness); neighbours differ clearly and same-shade pairs sit 6 to 49 km apart.
- The Lewisville Lake notch (outside every submarket in the MarketBeat map, about 47 sq km) is filled into Lewisville/Carrollton for a clean edge.
- Check against the MarketBeat trace (`dfw_labels_filled.npy`): 98.6% of the area is in the same
  submarket; per submarket the border shift is typically 45-90 m, 95th percentile 170-430 m, max 770 m.

## v3: Dallas-only map (superseded)
Modeled on the HPI Q3 2026 Dallas report map. Dallas side only: 14 of the 20 C&W submarkets (the five
Fort Worth ones and Mid Cities are left out). Dropdown is `Market overview` then the submarkets in HPI
order (CBD first, then north); Deep Ellum/East Dallas and Southwest Dallas, which HPI does not cover, go last.
- Blue shades: 9 blues, at most 2 submarkets per shade; `build_v3.py` scores every pair by colour difference weighted by closeness, so look-alike shades end up at least about 9 km apart.
- Highways: interstates (3 px) and ten main routes (2 px): US 75, DNT, PGBT, SH 121, 183, 114, 360,
  US 67, 175, 80. Built by `roads3.py` from TIGER names over a box wider than any view, so every line
  runs to another highway or the frame (`open ends: []`). Borders are re-snapped to this network.
- Overview labels every submarket in a navy box (small ones beside the shape with a leader); shields
  are placed where they do not hit a label. No airport labels.
- Picking a submarket zooms so it fills about half the frame (never tighter than about 12 km tall),
  turns it navy, and labels the neighbours still in view.
- Files: `dallas_page_data.json` (what the page embeds), `dallas_highways.json`; scripts
  `roads3.py`, `clean.py`, `build_v3.py`, `v3_template.html` (`/*DATA*/` is replaced by the page data).
- 15 landmark point-in-polygon checks pass on the re-snapped shapes.

## v2.1: clean borders
The smoothed borders still wobbled and ran beside, not on, the highways they follow. `clean.py`
replaces `finish.py`: a shared border within about 650 m of a highway (for 1.2 km or more) is moved
onto the highway line; everything else is straightened (Douglas-Peucker, 20 px, about 1 km);
spikes under 40 degrees, overlaps and small gaps are removed. The outer frame is never snapped and
airport outlines keep their shape. Result: `dfw_office_submarkets_clean.geojson`. Borders are 3 px
white (1.6 px on phones), highways `#7F8E9B` 1.3 px, so a border on a highway reads as a cased road.
15 landmark point-in-polygon checks pass. Trade-off: a border can sit up to about 1 km from the
MarketBeat line; `dfw_office_submarkets_smooth.geojson` stays as the closer trace.
Rebuild: `smooth.py` -> `mapshaper ... -simplify weighted interval=2.2 keep-shapes -o format=topojson no-quantization`
-> `clean.py topo georef dfw_highways.json out.json 12 22 20` -> page data -> `head.html + data + tail.html`.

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
