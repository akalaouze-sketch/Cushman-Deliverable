# DFW office submarket map: handoff package

Everything needed to put the new submarket map into the Enterprise dashboard, plus the standalone page, the source shapes, every screenshot, and the scripts that built it.

Live reference page (the look to match): https://claude.ai/artifact/Pey29D7JCAL9nHpABZmPxw

## What's in the folder

| Path | What it is |
|---|---|
| `dashboard/map-code.js` | Drop-in replacement for the dashboard's `mapSvg` and `mapCap` blocks. Plain JavaScript, no d3. |
| `dashboard/submarket-boundaries.json` | Replacement for the dashboard's `geo` dataset. Same rows and keys as today (`metro\|submarket`), same `stats_rows`, plus 7 new columns. Houston rows are unchanged. |
| `dashboard/map-context.json` | New dataset `mapctx`: highways, highway shields, the Dallas frame, outlines. One row per metro (DFW only for now). |
| `test-harness/harness.html` | Opens in any browser. Fakes the dashboard helpers and runs `map-code.js` unchanged, so you can see the dashboard version working before touching the dashboard. |
| `standalone/index.html` | The finished map as a single page (the artifact). `page-data.json` is the data it embeds. |
| `screenshots/map_*.png` | The standalone map: both overviews, all 20 submarket pages, phone, dark mode. |
| `screenshots/dashboard-port_*.png` | The dashboard version running in the test harness (Dallas, DFW, Preston Center, Fort Worth CBD, hover tooltip, Houston fallback). |
| `source/*.geojson` | The shapes as GeoJSON: all 20 submarkets, the Dallas-view shapes (filled to the frame), and the highways. |
| `source/build-scripts/` | The Python that builds the shapes and the page, in run order (see "Rebuild" below). |

## How the map behaves

- **Opens on the Dallas market overview.** The frame is cut to the Dallas submarkets: Southlake and Mid Cities on the left, Richardson/Plano and East Dallas on the right, a straight top edge, and I-30 at the bottom. The CBD sits where it does on the HPI map.
- **DFW overview** is one click away (the Dallas / DFW toggle, top right of the map). It shows all 20 submarkets including Fort Worth.
- **Pick a submarket** (dropdown or click): the map zooms so it fills about 60% of the frame, turns it navy with a white label box, and greys out the rest. Any airport in frame (DFW, Love Field) is shown in cream with a small label.
- **Styling.**
  - Colors: six soft blues, with no two neighbors sharing a shade.
  - Borders and highways: white borders. The interstates plus US 75 and the Tollway are drawn in grey.
  - Shields: one shield per route, eight at most.
  - Labels: plain navy text inside each submarket. A leader line is used only where the shape is too small for its name.
- **Hover:** shows the submarket name and its vacancy from the `subs` dataset, as the old map did.

## Paste-ready prompt for the Enterprise chat

Attach `map-code.js`, `submarket-boundaries.json`, `map-context.json` and two or three screenshots (`dashboard-port_dallas-overview.png`, `dashboard-port_preston-center.png`, `map_01_dallas-market-overview.png`), then paste:

```
I'm replacing the submarket map on this dashboard. Attached are three files and reference screenshots of the result.

1. Datasets
   - Replace the existing 'geo' dataset with the attached submarket-boundaries.json. Same rows, same keys
     ("metro|submarket"), same stats_rows; it adds columns dallas, geom_dallas, shade, label, label_m, hint, anchor.
     Houston rows are unchanged.
   - Add a new dataset named 'mapctx' from the attached map-context.json (one row: metro, ctx; ctx is a JSON string).
     Register it the same way 'geo' is registered so dash.data('mapctx') returns {status:'ok', data:[...rows]}.

2. Code
   - Replace the current dash.draw('mapSvg', ...) and dash.draw('mapCap', ...) blocks with the attached map-code.js,
     exactly as written. It uses only dash.draw, dash.data('geo'|'mapctx'|'subs'), dash.setParams, window.smSel,
     window.SMC and window.smTT, all of which the current map already uses. It has no d3 dependency.
   - At the top of map-code.js, OVERVIEW_PARAM is the value of the 'submarket' param that means "metro overview".
     Look at how this dashboard's dropdown returns to the metro view and set OVERVIEW_PARAM to that value.
     Tell me what you set it to.

3. Layout
   - Make the map panel (the element the mapSvg block draws into) the main element of the page: about 70-80% of the
     page height on the market overview and on every submarket view, full content width, aspect ratio about 1.3
     (width / height). Give the element an explicit height or aspect-ratio; the map fills whatever box it is given.
   - The old caption under the map now reads "Dallas market overview", "Dallas/Fort Worth overview" or the submarket name.
   - The old metro view shaded submarkets by vacancy (5-step ramp). The new map does not; vacancy stays in the hover
     tooltip. Remove any vacancy-ramp legend that refers to the map.

4. Check before saying it is done, and report each item as pass or fail:
   a. The page opens on the Dallas market overview: 14 submarkets in soft blues, white borders, grey highways,
      no submarket boxes except the shields, frame ending at I-30.
   b. The Dallas / DFW toggle switches to all 20 DFW submarkets and back.
   c. Choosing Preston Center (dropdown and click) zooms in, turns it navy with a white label box, greys the rest,
      shows Love Field in cream; the back button returns to the Dallas overview.
   d. Choosing Fort Worth CBD zooms inside the DFW map; back returns to the DFW overview.
   e. Hover shows "name · xx.x% vacant".
   f. No console errors. No horizontal scrollbar. The map prints to PDF with its colours.
   g. Houston still shows its submarkets (plain style, no highways) without errors.
Compare the result with the attached screenshots and list anything that looks different.
```

## Data dictionary

`submarket-boundaries.json` (one row per submarket, 39 rows: 20 DFW, 19 Houston)

| Column | Meaning |
|---|---|
| `key`, `name`, `metro`, `stats_rows`, `note`, `accuracy_m` | As today. `accuracy_m` is now 800 for DFW (simplified locator shapes). |
| `geom` | GeoJSON geometry (as a string) of the true submarket shape, used on the DFW overview and all zoomed pages. |
| `dallas` | `true` for the 14 submarkets in the Dallas view (the HPI set plus Mid Cities and East Dallas). |
| `geom_dallas` | GeoJSON (string) of the shape filled out to the Dallas frame edges. Used only on the Dallas overview. Empty for non-Dallas rows. |
| `shade` | 0-5, which of the six blues to use. Neighbors never share one. |
| `label`, `label_m` | Map label (`\|` marks a possible line break) and the short form used on phones. |
| `hint`, `anchor` | Placement hint for leader labels, and the label anchor point `[lon, lat]` (as a string). |

`map-context.json` (one row per metro): `ctx` holds `box` (data extent), `cut` (I-30 latitude, 32.742), `frame` (Dallas view `[west, south, east, north]`), `oa` / `od` / `od0` (outlines: whole metro, Dallas view, Dallas true shapes), `roads` (`t` 1 = interstate, 2 = other; `n` route name; `c` coordinates), and `shields`.

## Accuracy, said plainly

- **Source:** shapes are traced from the C&W MarketBeat Office Q3 2026 submarket map image. They are not C&W Research's shapefile, which is the exact source; the MarketBeat lists Andrew Matheny as the DFW contact.
- **Border handling:** a border that runs along a highway is drawn on the highway, and the rest are straightened.
- **Fit to the trace:** against the trace, 98.6% of the area falls in the same submarket. Border shifts are typically under 100 m and up to about 800 m. All 16 landmark checks pass (for example Bank of America Plaza in CBD, Galleria in LBJ, Legacy West in Legacy/Frisco, Sundance Square in Fort Worth CBD).
- **Dallas overview only:**
  - The edge submarkets are filled out to the frame, about 235 sq km in total. For example, Southlake and Lewisville split the empty top-left corner.
  - Lewisville Lake is filled into Lewisville/Carrollton.
  - These are drawing choices for that one view; zoomed pages show the true shapes.
- **Mid Cities** is in the Dallas view by request. HPI's report does not cover it.
- **Names:** the dashboard uses C&W names, not HPI's. Far North Dallas and Legacy/Frisco are roughly HPI's Lower and Upper Tollway, and West Love Field is roughly HPI's Stemmons.

## Known gaps

- `OVERVIEW_PARAM` must be checked in the dashboard (the prompt asks for it). If the back button or a second click doesn't return to the overview, that is the cause.
- On the Deep Ellum/East Dallas page, the North Central Expressway label sits over the selected area and is hard to read.
- On the North Fort Worth page, the Fort Worth CBD label is cramped at the bottom edge.
- Houston has no highways or Dallas-style view yet. It draws in the plain fallback style (see `dashboard-port_houston-fallback.png`).

## Rebuild (only if shapes or styling change)

Scripts are in `source/build-scripts/` (Python 3 with shapely, pyproj, pyshp, numpy; Node with mapshaper via npx; Playwright for screenshots). Steps 1 to 3 need the earlier pipeline's output: the shape topology file and the page data (`q_data.json`). The full chain is in `scripts/submarket_boundaries/v2/` in the repo.

1. Highways: `roads3.py <tl_2024_48_prisecroads.shp> roads3.json`. The Census TIGER 2024 Texas roads file is at www2.census.gov.
2. Base page data and shades: `build_v3.py`, then `quiet_shades.py` (six blues).
3. Clean the shapes, in this order:
   - `clean_topo.py`
   - `road_wedges.py`
   - `clean_topo.py` again

   This removes overlaps, spikes and gaps, and moves the slivers between a highway and a border to the neighbor.
4. Dallas view: `extend_dallas.py` (frame, straight top, fill to the edges).
5. Page: replace `/*DATA*/` in `q2_template.html` with the page data.
6. Dashboard files: rebuild `submarket-boundaries.json` and `map-context.json` from the page data. The column mapping is in the data dictionary above.
