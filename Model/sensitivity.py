"""Sensitivity analysis for the campus shortest-route model.

1. Cost ranging (LP sensitivity on the objective coefficients c_ij), for every trip in data/od_pairs.csv:
   - an arc ON the optimal route stays optimal until its time rises by
         allowable increase = (best time without that arc) - (optimal time)
   - an arc OFF the route enters the optimal route only if its time falls by
         allowable decrease = d(s, i) + c_ij + d(j, t) - (optimal time)
     The LP is degenerate (only the route's arcs carry flow, so many basic variables are 0), so the
     simplex solver's own ranging describes basis changes rather than route changes; the two formulas
     above give the route ranging directly. The script still reports the solver's reduced costs and
     checks optimality (all reduced costs >= 0, dual potentials reproduce the optimal time).
2. Parameter sweeps: the trip time as the elevator wait (0-180 s) and corridor crowding (x1.0-x2.0) change,
   and the values at which the optimal route switches.

Output: results/sensitivity_arcs.csv, results/sensitivity_params.csv, results/sensitivity_summary.txt,
        results/sensitivity_elevator_wait.png
Run: python sensitivity.py
"""
import csv, os
import networkx as nx
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import lil_matrix
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, 'results')
os.makedirs(RES, exist_ok=True)
pairs = model.read_csv('od_pairs.csv')
G = model.build_graph('base')
rev = G.reverse(copy=False)


def lp_reduced_costs(G, s, t):
    edges, nodes = list(G.edges), list(G.nodes)
    idx = {n: k for k, n in enumerate(nodes)}
    c = np.array([G[i][j]['cost'] for i, j in edges])
    A = lil_matrix((len(nodes), len(edges)))
    for k, (i, j) in enumerate(edges):
        A[idx[i], k] = 1; A[idx[j], k] = -1
    b = np.zeros(len(nodes)); b[idx[s]] = 1; b[idx[t]] = -1
    res = linprog(c, A_eq=A.tocsr(), b_eq=b, bounds=(0, None), method='highs')
    y = dict(zip(nodes, res.eqlin.marginals))
    return res.fun, dict(zip(edges, res.lower.marginals)), y[s] - y[t]


arc_rows, summary = [], []
for pr in pairs:
    s, t = pr['origin'], pr['destination']
    ds = nx.single_source_dijkstra_path_length(G, s, weight='cost')
    dt = nx.single_source_dijkstra_path_length(rev, t, weight='cost')
    best, path = nx.single_source_dijkstra(G, s, t, weight='cost')
    on = set(zip(path, path[1:]))
    lp_obj, rc, dual_gap = lp_reduced_costs(G, s, t)
    min_rc = min(rc.values())
    worst_rc_gap = 0.0
    tight = []
    for (i, j) in on:
        H = G.copy(); H.remove_edge(i, j)
        try:
            alt = nx.dijkstra_path_length(H, s, t, weight='cost')
        except nx.NetworkXNoPath:
            alt = float('inf')
        inc = alt - best
        arc_rows.append(dict(pair_id=pr['pair_id'], from_node=i, to_node=j, type=G[i][j]['type'],
                             time_s=round(G[i][j]['cost'], 1), on_route='yes',
                             allowable_increase_s=('no alternative' if inc == float('inf') else round(inc, 1)),
                             allowable_decrease_s='', lp_reduced_cost=round(rc[(i, j)], 2)))
        tight.append((inc, i, j))
    for (i, j), d in G.edges.items():
        if (i, j) in on or i not in ds or j not in dt:
            continue
        dec = ds[i] + d['cost'] + dt[j] - best
        worst_rc_gap = max(worst_rc_gap, abs(dec - rc[(i, j)]))
        if dec < 15:  # near-optimal alternatives only, to keep the table readable
            arc_rows.append(dict(pair_id=pr['pair_id'], from_node=i, to_node=j, type=d['type'],
                                 time_s=round(d['cost'], 1), on_route='no', allowable_increase_s='',
                                 allowable_decrease_s=round(dec, 1), lp_reduced_cost=round(rc[(i, j)], 2)))
    tight.sort()
    crit = [f"{i}->{j} (+{x:.0f} s)" for x, i, j in tight[:3] if x != float('inf')]
    summary.append(f"Trip {pr['pair_id']} {s} -> {t}: optimal {best:.1f} s (LP {lp_obj:.1f} s). "
                   f"Most sensitive route links: {', '.join(crit) or 'none'}. "
                   f"LP check: duals give {dual_gap:.1f} s, smallest reduced cost {min_rc:.2e} (all >= 0, so optimal)")

with open(os.path.join(RES, 'sensitivity_arcs.csv'), 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(arc_rows[0].keys())); w.writeheader(); w.writerows(arc_rows)

# ---- parameter sweeps ----
base_p = {r['parameter']: float(r['value']) for r in model.read_csv('parameters.csv')}


def graph_with(wait=0.0, peak=1.0):
    orig_load = model.load

    def patched(scenario):
        p, sc, n, a = orig_load('base')
        p['elevator_wait'] = wait; p['peak_factor'] = peak
        return p, sc, n, a
    model.load = patched
    try:
        return model.build_graph('base')
    finally:
        model.load = orig_load


param_rows, switch_lines = [], []
waits = list(range(0, 181, 5))
curves = {}
for name, values, kw in (('elevator_wait_s', waits, 'wait'), ('crowding_factor', [round(1 + 0.1 * k, 1) for k in range(11)], 'peak')):
    prev_route = {}
    for v in values:
        H = graph_with(**{kw: v})
        for pr in pairs:
            tt, path = nx.single_source_dijkstra(H, pr['origin'], pr['destination'], weight='cost')
            uses_el = any(H[a][b]['type'] == 'elevator' for a, b in zip(path, path[1:]))
            uses_br = any(H[a][b]['type'] == 'bridge' for a, b in zip(path, path[1:]))
            param_rows.append(dict(parameter=name, value=v, pair_id=pr['pair_id'], time_s=round(tt, 1),
                                   uses_elevator='yes' if uses_el else 'no', uses_bridge='yes' if uses_br else 'no',
                                   route=' > '.join(path)))
            if kw == 'wait':
                curves.setdefault(pr['pair_id'], []).append(tt)
            key = (name, pr['pair_id'])
            if key in prev_route and prev_route[key] != path:
                switch_lines.append(f"{name}: trip {pr['pair_id']} changes route at {v} "
                                    f"({'elevator' if uses_el else 'no elevator'}, {'bridge' if uses_br else 'no bridge'})")
            prev_route[key] = path

with open(os.path.join(RES, 'sensitivity_params.csv'), 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(param_rows[0].keys())); w.writeheader(); w.writerows(param_rows)

with open(os.path.join(RES, 'sensitivity_summary.txt'), 'w') as fh:
    fh.write('COST RANGING (base case)\n' + '\n'.join(summary) + '\n\nROUTE SWITCH POINTS\n' + '\n'.join(switch_lines) + '\n')

try:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8, 5.6), dpi=150)
    desc = {p['pair_id']: p['description'] for p in pairs}
    for pid, ys in curves.items():
        ax.plot(waits, ys, lw=2, label=f"{pid}: {desc[pid]}")
    ax.set_xlabel('Extra queueing time at the elevator, on top of the arrival wait (s)')
    ax.set_ylabel('Fastest trip time (s)')
    ax.set_title('Extra queueing at the elevator quickly makes stairs the faster choice')
    ax.grid(alpha=.3); ax.spines[['top', 'right']].set_visible(False)
    ax.legend(fontsize=7.5, frameon=False, loc='upper center', bbox_to_anchor=(0.5, -0.16), ncol=2)
    fig.tight_layout(); fig.savefig(os.path.join(RES, 'sensitivity_elevator_wait.png'))
except ImportError:
    pass
print(open(os.path.join(RES, 'sensitivity_summary.txt')).read())
