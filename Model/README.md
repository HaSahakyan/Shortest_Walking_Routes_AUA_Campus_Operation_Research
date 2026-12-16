# AUA campus shortest walking routes – network model

Draft network built from the 13 evacuation-plan photos (14 Dec 2026). The structure, formulas and solver are final; **all lengths and times are placeholders until the field measurements are entered** (see "What to replace").

## Folder layout

| Path | What it is |
| --- | --- |
| `data/nodes.csv` | 186 network points: stairs, elevators, corridor junctions, entrances, bridge ends, outdoor/park points. `x_px, y_px` are pixel positions on the rectified sheet named in `sheet`. |
| `data/arcs.csv` | 304 walkable links. Blank `length_m` = computed from the plan; `open = no` closes a link. |
| `data/parameters.csv` | Walking speed, stair and elevator times, entrance delay, peak factor. |
| `data/sheet_scales.csv` | Metres per pixel. Only `MB-3-1` and `PAB-1-1` need a measured value; other sheets follow by the plan-matching ratio. |
| `data/od_pairs.csv` | Origin–destination pairs to solve (6 examples; replace with the real ones). |
| `model.py` | Builds the network, solves every pair with Dijkstra and with the LP, checks they agree, runs scenarios. |
| `results/routes.csv` | Output: time, distance and route for each pair and scenario. |
| `network_maps/` | The network drawn on each floor plan: use these to check and correct node positions, and in the slides. |
| `scripts/` | How the data was produced (`rectify.py`, `build_network_data.py`, `align_templates.py`, `draw_network.py`). Run once; edit the CSV files from now on. |
| `../Floor Plans/Rectified/` | Flattened plan sheets (`-rect.jpg`) and copies with a 100 px grid (`-grid.jpg`) for reading coordinates. |

## Run it

```
pip install networkx scipy numpy
python model.py                  # base case
python model.py --scenario all   # base, accessible, elevator_slow, bridge_closed, peak
python scripts/draw_network.py   # redraw the maps after moving nodes (needs opencv-python)
```

## Model

Directed graph G = (N, A). Every corridor, bridge and outdoor link is two arcs (one per direction); stairs have different up and down costs.

Arc cost c_ij (seconds):

| Arc type | Cost |
| --- | --- |
| corridor, bridge | length_m / walk_speed × peak_factor |
| outdoor, park | length_m / walk_speed |
| entrance | length_m / walk_speed + entrance_delay |
| stairs (one floor) | stair_up_per_floor or stair_down_per_floor |
| elevator, floor a → b | elevator_wait + elevator_ride_per_floor × abs(a − b) |

length_m from the plan = pixel distance × m_per_px of the sheet.

**Time first.** The model works in seconds. A value in `arcs.csv` → `time_s` (the measured average from the field log's Times tab) is used as the arc's cost directly. Only arcs without `time_s` fall back to length ÷ walking speed. Stairs and elevators take their times from `parameters.csv`.

LP (one unit of flow from origin s to destination t):

    min   Σ c_ij x_ij
    s.t.  Σ_j x_ij − Σ_j x_ji = 1 if i = s, −1 if i = t, 0 otherwise   (for every node i)
          0 ≤ x_ij ≤ 1

The flow-balance matrix is totally unimodular, so the LP returns a 0/1 route without integer constraints. `model.py` checks three things on every run: LP time = Dijkstra time, no fractional x, and dual potentials π_s − π_t = shortest time (the "dual_gap_s" column).

Solver: SciPy `linprog` (HiGHS). PuLP 4.x no longer bundles a solver, so it is not used. The full network has 608 arc variables, above the free Excel Solver limit of 200; use Excel Solver only for the small hand example.

## Key modelling facts from the plans

- The bridge joins **MB floor 3 and PAB floor 1**, so the buildings' floor numbers are offset. The `level` column uses MB floor = level and PAB floor f = level f + 2.
- MB floors 2–6 share one layout; floor 1 adds the main entrance and north exits; the basement is modelled only by its main stairs and elevators.
- PAB has three ways between floors: the west evacuation stairs (WES), the central stairs by the elevators (CS) and the north-east block stairs (NES, NEIS).
- Node positions on MB-3-1 and PAB-1-1 were read from the plans; other floors use the same template moved by feature matching (`coord_source` says which).

## What to replace (in this order)

1. `sheet_scales.csv`: tape-measure one long straight corridor on MB floor 3 and on PAB floor 1, find its pixel length on the `-grid.jpg` sheet, set `m_per_px`.
2. `parameters.csv`: walking speed, stair up/down per floor, elevator wait and ride, entrance delay: averages from the Measurements tab.
3. `arcs.csv`: the bridge length (placeholder 30 m) and all outdoor/park lengths (placeholders) from Google Maps measurement and the site walk.
4. `nodes.csv`: correct any node that sits off a corridor on `network_maps/`, and add the classroom/library/cafeteria nodes the team chooses as destinations.
5. `od_pairs.csv`: the real origin–destination pairs.

## Draft results (placeholder data, for checking only)

- All 30 runs (6 pairs × 5 scenarios): LP = Dijkstra, no fractional values, duals reproduce every time.
- The bridge matters most: closing it adds 34–144 s to cross-building trips (pair 4: 171 s → 316 s).
- Elevators never appear in the stair-allowed routes with the placeholder times, so a 120 s wait changes nothing; in the accessible case they add 27–64 s.
- Peak congestion (×1.5 on corridors) adds 30–70 s per trip.


## Update 16 Dec 2026 (overrides older notes above)

- Network: 110 points, 189 links (378 directed arcs), edited in the online network editor; almost every link has a measured `time_s`.
- Elevator cost = arrival wait (ride from the furthest floor that elevator serves + 13 s doors) + `elevator_wait` (extra queue, 0 in base) + 13 s doors + ride. Ride: MB 4.5 s/floor (typed per arc), PAB 5.5 s + 3 s/floor.
- Stairs: a single `time_s` applies both ways; `UP/DOWN` gives separate times.
- Peak scenario (x1.5): corridors, bridge, MB main stairs, PAB central stairs (CS, CS1) and elevators; evacuation and south stairs unchanged.
- Scenarios: base, accessible (no stairs), elevator_slow (+60 s queue), bridge_closed, peak.
- `sensitivity.py`: cost ranging per trip and route switch points; `worked/`: hand Dijkstra + Excel Solver example.
