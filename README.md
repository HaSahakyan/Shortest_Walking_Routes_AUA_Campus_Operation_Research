# Shortest walking routes on the AUA campus

IESM 220 Operations Research 1 course project (Fall 2026) by Hasmik Sahakyan, Elen Antapyan and Levon Gevorgyan.

The AUA Main Building, the Paramaz Avedisian Building, the bridge between them and Triangle Park are modelled as a network of 110 points and 378 directed links, each costed in measured seconds. The fastest route for each trip is found with Dijkstra's algorithm and as a linear program (minimum-cost flow), under five scenarios: base, no elevators, bridge closed, elevator queue and peak hour.

## What is in this folder

| Path | What it is |
| --- | --- |
| `Documents/Draft report.docx` (and `.pdf`) | Draft report, rubric order. 8 pages now; the limit is 4–6, so it needs cutting. |
| `Documents/Project plan.docx` | Plan, scope, data checklist, status and remaining work |
| `Documents/AUA routes field log.xlsx` | All field timings (Times and Field data tabs) and the floor-plan photo log |
| `Model/` | The network model: data, code, results (see `Model/README.md`) |
| `Model/data/` | `nodes.csv` (110 points), `arcs.csv` (189 links with times), `parameters.csv`, `od_pairs.csv` (trips), `sheet_scales.csv` |
| `Model/model.py` | Dijkstra + linear program for every trip and scenario → `results/routes.csv` |
| `Model/sensitivity.py` | Cost ranging and route switch points → `results/sensitivity_*` |
| `Model/worked/worked_example_solver.xlsx` | Hand Dijkstra table + Excel Solver LP on a 17-point subnetwork |
| `Model/network_maps/` | The network drawn on every floor plan (useful for slides) |
| `Floor Plans/Organized/` | Renamed plan photos (MB-…, PAB-…, SITE-1) |
| `Floor Plans/Rectified/` | Straightened plans, plus copies with a coordinate grid |

## Run the model

```
cd Model
pip install -r requirements.txt
python model.py --scenario all     # all trips, all scenarios
python sensitivity.py              # cost ranging, switch points, chart
python worked/build_worked_example.py   # rebuild the Excel worked example
```

## Point names

`<building><floor>-<code>`, e.g. `PAB2-CS` = PAB floor 2, central stairs; `MBB-LAB` = MB floor −1 (basement), lab.
MB floor 3 is level with PAB floor 1 (the bridge).

| Code | Meaning |
| --- | --- |
| MSW / MSE | MB main stairs west / east |
| SSW / SSE | MB south stairs west / east |
| ELW / ELE | MB elevators west / east |
| WW / EW, SCW / SCC / SCE | MB west / east wing; south corridor west / centre / east |
| ENT, BR, LS, LAB | Entrance, bridge door, lab stairs, lab |
| CS, CS1, EL | PAB central stairs, entrance flight 0↔1, elevators |
| WES, NES, NEJ | PAB west evacuation stairs, north-east stairs, north-east block door |
| CW / CX / CE / LC | PAB main corridor west end / north exit / east end; west-wing door |
| UE | PAB Union Entrance |
| OUT-MB, OUT-PAB, PARK-N, PARK-S | Street outside each entrance; Triangle Park gates |

## Model rules (current)

- Every link costs its measured time in seconds.
- Elevator = arrival wait (ride from the furthest floor it serves + 13 s doors) + 13 s doors + ride. Ride: MB 4.5 s/floor; PAB timed for every pair of floors (about 5 s/floor, 9 s from floor 0 to 1).
- Peak hour multiplies corridors, bridge, MB main stairs, PAB central stairs and elevators by 1.5; evacuation and south stairs stay normal.

## Online tools (owner must share them with you)

- Campus network editor + route calculator: https://claude.ai/artifact/EvYXMUfftcKaPMiseVoWcf
