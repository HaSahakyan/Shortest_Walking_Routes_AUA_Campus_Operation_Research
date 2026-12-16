# AUA campus shortest walking routes – team handoff

IESM 220 Operations Research 1 · Course project · state as of 16 Dec 2026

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
pip install networkx scipy numpy matplotlib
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
- Elevator = arrival wait (ride from the furthest floor it serves + 13 s doors) + 13 s doors + ride. Ride: MB 4.5 s/floor; PAB 5.5 s + 3 s/floor.
- Peak hour multiplies corridors, bridge, MB main stairs, PAB central stairs and elevators by 1.5; evacuation and south stairs stay normal.

## Online tools (owner must share them with you)

- Campus network editor + route calculator: https://claude.ai/artifact/EvYXMUfftcKaPMiseVoWcf
- Draft report (live doc): https://claude.ai/artifact/CfxBCfR4YJn4ttjz1WCqtD
- Project plan (live doc): https://claude.ai/artifact/MvJWdjPoC6M36J9Z1oa9JN
- Field log (live sheet): https://claude.ai/artifact/AFxJFbvmeoLAQ76PEfyjua

The files in this folder are copies from 16 Dec; edits to the online versions do not update them.

## Still to do

1. Choose the final 8–12 trips (from the class schedule) → `Model/data/od_pairs.csv`, add destination points in the editor.
2. Field: elevator arrival waits (MB and PAB, peak and off-peak), peak-hour corridor times, PAB entrance → street, repeat single-trial values (MB stairs, MB elevator).
3. Validation: walk 3–5 optimal routes with a stopwatch and compare with the model.
4. Rerun `model.py` and `sensitivity.py`, update the report numbers, cut the report to 6 pages.
5. Slides (10 min + 5 min Q&A, every member presents): route maps, the elevator-queue chart, the scenario table, recommendations.
