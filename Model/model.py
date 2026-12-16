"""AUA campus shortest walking routes: network model, Dijkstra and LP.

Usage:
    python model.py                      # base case, all O-D pairs in data/od_pairs.csv
    python model.py --scenario all       # base + accessible + elevator 120 s + bridge closed + peak 1.5
    python model.py --scenario accessible

Data (edit these, not the code):
    data/nodes.csv        network points, with pixel coordinates on the rectified plan sheets
    data/arcs.csv         walkable links; blank length_m = computed from the plan
    data/parameters.csv   speeds and times (replace placeholders with field measurements)
    data/sheet_scales.csv metres per pixel: measured on MB-3-1 and PAB-1-1, other sheets follow by ratio
    data/od_pairs.csv     origin-destination pairs to solve

Arc cost c_ij in seconds (a value in arcs.csv time_s is used as measured, before any rule below):
    corridor / bridge / outdoor / park : length_m / walk_speed * peak_factor
    entrance                            : length_m / walk_speed + entrance_delay
    stairs (one floor)                  : stair_up:<KEY> / stair_down:<KEY> if given, else stair_up_per_floor / stair_down_per_floor
    elevator (floor a to floor b)       : arrival wait + elevator_wait (extra queue) + elevator_door_cycle + ride(|a - b|)
                                          arrival wait = ride from the furthest floor that elevator serves to a (timed ride if there is one), + door cycle
                                          ride(d) = elevator_ride_base + elevator_ride_per_floor * d (per building), or the arc's time_s
    peak scenario                       : corridors, bridge, central/main stairs (CS, CS1, MSW, MSE) and elevators x peak_factor;
                                          evacuation stairs and other stairs unchanged (empty at peak)

LP (min-cost flow of one unit from s to t):
    min  sum c_ij x_ij
    s.t. sum_j x_ij - sum_j x_ji = 1 (i = s), -1 (i = t), 0 otherwise
         0 <= x_ij <= 1
The constraint matrix is totally unimodular, so the LP optimum is 0/1 and equals the Dijkstra route.
The duals of the flow-balance rows are node potentials; pi_s - pi_t equals the shortest time.
"""
import argparse, csv, math, os, sys
import networkx as nx
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import lil_matrix

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, 'data')
RESULTS = os.path.join(HERE, 'results')


def read_csv(name):
    with open(os.path.join(DATA, name), newline='', encoding='utf-8') as fh:
        return list(csv.DictReader(fh))


def load(scenario):
    p = {r['parameter']: float(r['value']) for r in read_csv('parameters.csv')}

    sc = read_csv('sheet_scales.csv')
    ref = {r['sheet']: float(r['m_per_px']) for r in sc if r['m_per_px'].strip()}
    scales = {r['sheet']: float(r['m_per_px']) if r['m_per_px'].strip()
              else ref[r['reference_sheet']] / float(r['ratio_to_reference']) for r in sc}
    nodes = {r['node_id']: r for r in read_csv('nodes.csv')}
    arcs = read_csv('arcs.csv')
    if scenario == 'elevator_slow':
        p['elevator_wait'] = 60                # an extra minute of queueing on top of the arrival wait
    if scenario == 'peak':
        p['peak_factor'] = 1.5
    return p, scales, nodes, arcs


def floor_num(n):
    # MB has no floor 0: the basement (B) is one floor below floor 1, so it counts as 0 for floor distances.
    f = n['floor']
    return 0 if f == 'B' else int(f)


def arc_length(a, nodes, scales):
    if a['length_m'].strip():
        return float(a['length_m'])
    u, v = nodes[a['from_node']], nodes[a['to_node']]
    if not (u['x_px'] and v['x_px']):
        raise ValueError(f"No length and no coordinates for {a['from_node']} -> {a['to_node']}")
    if u['sheet'] != v['sheet']:
        raise ValueError(f"Arc {a['from_node']} -> {a['to_node']} spans two sheets; give length_m")
    px = math.dist((float(u['x_px']), float(u['y_px'])), (float(v['x_px']), float(v['y_px'])))
    return px * scales[u['sheet']]


CROWDED_STAIRS = {'CS', 'CS1', 'MSW', 'MSE'}  # central/main stairs: slowed by the peak factor
# PAB evacuation stairs (WES) stay empty at peak, so they and the other stairs keep their normal times.


def elevator_shafts(arcs, nodes):
    """Floors served by each elevator shaft, keyed by (building, code), e.g. ('PAB', 'EL')."""
    shafts = {}
    for a in arcs:
        if a['type'] == 'elevator' and a['open'].strip().lower() == 'yes':
            for x in (a['from_node'], a['to_node']):
                key = (nodes[x]['building'], x.split('-', 1)[1])
                shafts.setdefault(key, set()).add(floor_num(nodes[x]))
    return shafts


def build_graph(scenario='base'):
    p, scales, nodes, arcs = load(scenario)
    pk = p['peak_factor']
    shafts = elevator_shafts(arcs, nodes)
    measured_ride = {}                       # (building, code, {floor a, floor b}) -> timed ride in seconds
    for a in arcs:
        if a['type'] == 'elevator' and a.get('time_s', '').strip():
            u, v = nodes[a['from_node']], nodes[a['to_node']]
            measured_ride[(u['building'], a['from_node'].split('-', 1)[1],
                           frozenset((floor_num(u), floor_num(v))))] = float(a['time_s'])

    def ride(b, floors):
        g = lambda k: p.get(f'{k}:{b}', p.get(k, 0.0))
        return g('elevator_ride_base') + g('elevator_ride_per_floor') * floors if floors else 0.0

    def arrival_wait(n):
        """Elevator coming from the furthest floor it serves to floor n, plus one door cycle."""
        b, key, f = n['building'], n['node_id'].split('-', 1)[1], floor_num(n)
        served = shafts.get((b, key), {f})
        far_floor = max(served, key=lambda x: abs(f - x))
        far = abs(f - far_floor)
        measured = measured_ride.get((b, key, frozenset((f, far_floor))))
        r = measured if measured is not None else ride(b, far)   # use the timed ride when there is one
        return r + p['elevator_door_cycle']

    G = nx.DiGraph()
    for nid, n in nodes.items():
        G.add_node(nid, **n)
    for a in arcs:
        if a['open'].strip().lower() != 'yes':
            continue
        t = a['type']
        if scenario == 'accessible' and t == 'stairs':
            continue
        if scenario == 'bridge_closed' and t == 'bridge':
            continue
        u, v = a['from_node'], a['to_node']
        if t == 'stairs':
            up = floor_num(nodes[v]) > floor_num(nodes[u])
            key = u.split('-', 1)[1]             # e.g. WES, CS, MSW: a stair-specific time wins
            t_up = p.get(f'stair_up:{key}', p['stair_up_per_floor'])
            t_down = p.get(f'stair_down:{key}', p['stair_down_per_floor'])
            ts = a.get('time_s', '').strip()
            if '/' in ts:                          # this flight's own time, "UP/DOWN"
                t_up, t_down = (float(x) for x in ts.split('/'))
            elif ts:                               # one measured time, both directions
                t_up = t_down = float(ts)
            f = pk if key in CROWDED_STAIRS else 1.0
            c_uv = (t_up if up else t_down) * f
            c_vu = (t_down if up else t_up) * f
            G.add_edge(u, v, cost=c_uv, type=t, length=None)
            G.add_edge(v, u, cost=c_vu, type=t, length=None)
            continue
        if t == 'elevator':
            # cost = arrival wait at the boarding floor + extra queue wait + door cycle + ride
            b = nodes[u]['building']
            d = abs(floor_num(nodes[u]) - floor_num(nodes[v]))
            ts = a.get('time_s', '').strip()       # a measured ride time replaces the ride formula
            r = float(ts) if ts else ride(b, d)
            for x, y in ((u, v), (v, u)):
                c = (arrival_wait(nodes[x]) + p['elevator_wait'] + p['elevator_door_cycle'] + r) * pk
                G.add_edge(x, y, cost=c, type=t, length=None)
            continue
        if a.get('time_s', '').strip():           # measured time wins over length / speed
            c = float(a['time_s'])
            L = float(a['length_m']) if a['length_m'].strip() else None
            if t in ('corridor', 'bridge'):
                c *= pk
            G.add_edge(u, v, cost=c, type=t, length=L)
            G.add_edge(v, u, cost=c, type=t, length=L)
            continue
        L = arc_length(a, nodes, scales)
        c = L / p['walk_speed']
        if t in ('corridor', 'bridge'):
            c *= pk
        if t == 'entrance':
            c += p['entrance_delay']
        G.add_edge(u, v, cost=c, type=t, length=L)
        G.add_edge(v, u, cost=c, type=t, length=L)
    return G


def solve_dijkstra(G, s, t):
    cost, path = nx.single_source_dijkstra(G, s, t, weight='cost')
    return cost, path


def solve_lp(G, s, t):
    """Min-cost flow LP solved with SciPy's HiGHS solver (no extra install needed)."""
    edges = list(G.edges)
    nodes = list(G.nodes)
    idx = {n: k for k, n in enumerate(nodes)}
    c = np.array([G[i][j]['cost'] for i, j in edges])
    A = lil_matrix((len(nodes), len(edges)))
    for k, (i, j) in enumerate(edges):
        A[idx[i], k] = 1     # flow out of i
        A[idx[j], k] = -1    # flow into j
    b = np.zeros(len(nodes)); b[idx[s]] = 1; b[idx[t]] = -1
    res = linprog(c, A_eq=A.tocsr(), b_eq=b, bounds=(0, 1), method='highs')
    if res.status != 0:
        return None, None, None
    xval = res.x
    used = {edges[k]: xval[k] for k in range(len(edges)) if xval[k] > 1e-6}
    path, cur = [s], s
    while cur != t:
        cur = next(j for (i, j) in used if i == cur)
        path.append(cur)
    duals = {n: res.eqlin.marginals[idx[n]] for n in nodes}
    fractional = any(abs(v - round(v)) > 1e-6 for v in used.values())
    return res.fun, path, (duals, fractional, len(edges))


def describe(G, path):
    steps = []
    for u, v in zip(path, path[1:]):
        e = G[u][v]
        steps.append(f"{u} -> {v} [{e['type']}, {e['cost']:.0f} s]")
    return steps


def run(scenario, pairs, verbose=True):
    G = build_graph(scenario)
    rows = []
    for pr in pairs:
        s, t = pr['origin'], pr['destination']
        try:
            dc, dp = solve_dijkstra(G, s, t)
        except nx.NetworkXNoPath:
            rows.append(dict(scenario=scenario, pair_id=pr['pair_id'], origin=s, destination=t,
                             dijkstra_s='no path', lp_s='', match='', dual_gap_s='', distance_m='', route=''))
            continue
        lc, lp_path, extra = solve_lp(G, s, t)
        duals, fractional, nvars = extra
        dual_gap = duals[s] - duals[t]
        dist = sum(G[u][v]['length'] or 0 for u, v in zip(dp, dp[1:]))
        match = abs(dc - lc) < 1e-6 and not fractional
        rows.append(dict(scenario=scenario, pair_id=pr['pair_id'], origin=s, destination=t,
                         dijkstra_s=round(dc, 1), lp_s=round(lc, 1), match='yes' if match else 'NO',
                         dual_gap_s=round(dual_gap, 1), distance_m=round(dist, 1), route=' > '.join(dp)))
        if verbose:
            print(f"\n[{scenario}] {pr['pair_id']}: {s} -> {t}  {dc:.0f} s ({dc/60:.1f} min), "
                  f"horizontal distance {dist:.0f} m, LP = Dijkstra: {match}, LP variables: {nvars}")
            for line in describe(G, dp):
                print('   ', line)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--scenario', default='base',
                    choices=['base', 'accessible', 'elevator_slow', 'bridge_closed', 'peak', 'all'])
    ap.add_argument('--quiet', action='store_true')
    args = ap.parse_args()
    pairs = read_csv('od_pairs.csv')
    scen = ['base', 'accessible', 'elevator_slow', 'bridge_closed', 'peak'] if args.scenario == 'all' else [args.scenario]
    rows = []
    for sc in scen:
        rows += run(sc, pairs, verbose=not args.quiet)
    os.makedirs(RESULTS, exist_ok=True)
    out = os.path.join(RESULTS, 'routes.csv')
    with open(out, 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    print(f'\nSaved {len(rows)} results to {out}')
    if any(r['match'] == 'NO' for r in rows):
        sys.exit('LP and Dijkstra disagree on at least one pair: check the data.')


if __name__ == '__main__':
    main()
