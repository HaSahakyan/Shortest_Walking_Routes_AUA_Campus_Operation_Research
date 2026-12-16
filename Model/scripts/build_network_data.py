"""Generate the first draft of nodes.csv and arcs.csv from the floor-plan templates.

Run once to create the files; after that, edit the CSV files directly (they are the source of truth).
Pixel coordinates are on the rectified sheets (2970 x 2100 px) in Floor Plans/Rectified.
"""
import csv, os

OUT = os.path.join(os.path.dirname(__file__), '..', 'data')
os.makedirs(OUT, exist_ok=True)

# Absolute level: the bridge joins MB floor 3 and PAB floor 1, so PAB floor f sits at level f + 2.
LEVEL = {'MB': lambda f: f, 'PAB': lambda f: f + 2}

# ---------- Main Building template (read from MB-3-1-rect.jpg) ----------
MB_NODES = {  # key: (type, x, y, description)
    'NWS': ('stair', 1310, 720, 'North-west stairs (north wing)'),
    'NES': ('stair', 1990, 720, 'North-east stairs (north wing)'),
    'ARCW': ('junction', 1290, 1010, 'North arc corridor, west end'),
    'ARCC': ('junction', 1650, 990, 'North arc corridor, centre'),
    'ARCE': ('junction', 2010, 1010, 'North arc corridor, east end'),
    'WH': ('junction', 1110, 1110, 'West hall (bridge side)'),
    'EH': ('junction', 2210, 1110, 'East hall'),
    'MSW': ('stair', 1310, 1170, 'Main stairs west'),
    'MSE': ('stair', 2010, 1170, 'Main stairs east'),
    'ELW': ('elevator', 1280, 1300, 'Elevator lobby west'),
    'ELE': ('elevator', 2030, 1300, 'Elevator lobby east'),
    'WW': ('junction', 1220, 1450, 'West wing corridor'),
    'EW': ('junction', 2110, 1450, 'East wing corridor'),
    'SWS': ('stair', 1240, 1730, 'South-west stairs'),
    'SES': ('stair', 2070, 1730, 'South-east stairs'),
    'SCW': ('junction', 1420, 1750, 'South corridor west'),
    'SCC': ('junction', 1650, 1750, 'South corridor centre'),
    'SCE': ('junction', 1880, 1750, 'South corridor east'),
    'SSW': ('stair', 1360, 1800, 'South stairs west'),
    'SSE': ('stair', 1940, 1800, 'South stairs east'),
}
MB_EDGES = [('NWS', 'ARCW'), ('NES', 'ARCE'), ('ARCW', 'ARCC'), ('ARCC', 'ARCE'), ('ARCW', 'WH'),
            ('ARCE', 'EH'), ('WH', 'MSW'), ('EH', 'MSE'), ('MSW', 'ELW'), ('MSE', 'ELE'),
            ('WH', 'WW'), ('EH', 'EW'), ('ELW', 'WW'), ('ELE', 'EW'), ('WW', 'SWS'), ('EW', 'SES'),
            ('WW', 'SCW'), ('EW', 'SCE'), ('SCW', 'SCC'), ('SCC', 'SCE'), ('SCW', 'SSW'), ('SCE', 'SSE')]
MB_FLOORS = ['B', 1, 2, 3, 4, 5, 6]
MB_FLOOR_NUM = {'B': -1, 1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6}
MB_SHEET = {'B': 'MB-B-1', 1: 'MB-1-1', 2: 'MB-2-2', 3: 'MB-3-1', 4: 'MB-4-1', 5: 'MB-5-1', 6: 'MB-6-1'}
# Vertical connectors and the floors they serve (to verify on site)
MB_VERTICAL = {'MSW': MB_FLOORS, 'MSE': MB_FLOORS, 'ELW': MB_FLOORS, 'ELE': MB_FLOORS,
               'NWS': [1, 2, 3, 4, 5, 6], 'NES': [1, 2, 3, 4, 5, 6],
               'SWS': [1, 2, 3, 4, 5, 6], 'SES': [1, 2, 3, 4, 5, 6],
               'SSW': [1, 2, 3, 4, 5, 6], 'SSE': [1, 2, 3, 4, 5, 6]}
MB_EXTRA = [  # (floor, key, type, x, y, desc, links)
    (1, 'ENT', 'entrance', 1650, 1900, 'Main entrance (south, Baghramyan Ave)', ['SCC']),
    (1, 'NXW', 'entrance', 1290, 640, 'North exit west', ['NWS']),
    (1, 'NXE', 'entrance', 1990, 640, 'North exit east', ['NES']),
    (3, 'BR', 'bridge', 1040, 1030, 'Bridge door to PAB (168 cm door)', ['WH']),
]

# ---------- PAB template (read from PAB-1-1-rect.jpg; west end from PAB-2-1) ----------
PAB_NODES = {
    'WES': ('stair', 870, 1300, 'West evacuation stairs'),
    'CW': ('junction', 960, 1170, 'Main corridor, west end'),
    'CX': ('junction', 1240, 1170, 'Main corridor at north exit'),
    'CM': ('junction', 1550, 1170, 'Main corridor, middle'),
    'CE': ('junction', 1820, 1170, 'Main corridor, east end'),
    'LC': ('junction', 1900, 1320, 'Lower corridor to core'),
    'CORE': ('junction', 2200, 1320, 'Core lobby'),
    'CS': ('stair', 2080, 1240, 'Central stairs (by elevators)'),
    'EL': ('elevator', 2280, 1230, 'Elevator bay'),
    'NEJ': ('junction', 2400, 1000, 'North-east block junction'),
    'NEIS': ('stair', 2430, 1060, 'North-east block inner stairs'),
    'NES': ('stair', 2670, 650, 'North-east stairs'),
}
PAB_EDGES = [('WES', 'CW'), ('CW', 'CX'), ('CX', 'CM'), ('CM', 'CE'), ('CE', 'LC'), ('LC', 'CORE'),
             ('CORE', 'CS'), ('CORE', 'EL'), ('CORE', 'NEJ'), ('NEJ', 'NEIS'), ('NEJ', 'NES')]
PAB_FLOORS = [1, 2, 3, 4]
PAB_SHEET = {0: 'PAB-0-1', 1: 'PAB-1-1', 2: 'PAB-2-1', 3: 'PAB-3-1', 4: 'PAB-4-1'}
PAB_VERTICAL = {'CS': [0, 1, 2, 3, 4], 'EL': [0, 1, 2, 3, 4], 'WES': [1, 2, 3, 4],
                'NES': [1, 2, 3, 4], 'NEIS': [1, 2, 3, 4]}
PAB_EXTRA = [
    (0, 'ENT', 'entrance', 2200, 1500, 'Main entrance (entrance level)', ['CS', 'EL']),
    (0, 'CS', 'stair', 2080, 1240, 'Central stairs (by elevators)', []),
    (0, 'EL', 'elevator', 2280, 1230, 'Elevator bay', []),
    (1, 'BR', 'bridge', 2380, 1200, 'Bridge door to MB', ['CORE']),
    (1, 'NX', 'entrance', 1240, 850, 'North exit', ['CX']),
]

nodes, arcs = [], []

def nid(b, f, k):
    return f'{b}{f}-{k}'

def add_node(b, f, k, t, x, y, d, src):
    fnum = MB_FLOOR_NUM[f] if b == 'MB' else f
    nodes.append(dict(node_id=nid(b, f, k), building=b, floor=f, level=LEVEL[b](fnum), type=t,
                      x_px=x, y_px=y, sheet=(MB_SHEET if b == 'MB' else PAB_SHEET)[f],
                      coord_source=src, description=d))

def add_arc(a, b, t, length='', src='plan_estimate', note=''):
    arcs.append(dict(from_node=a, to_node=b, type=t, length_m=length, length_source=src, open='yes', notes=note))

for f in MB_FLOORS:
    src = 'MB-3 template' if f != 3 else 'digitized'
    for k, (t, x, y, d) in MB_NODES.items():
        if t in ('stair', 'elevator') and f not in MB_VERTICAL[k]:
            continue
        if f == 'B' and t not in ('stair', 'elevator'):
            continue
        add_node('MB', f, k, t, x, y, d, src)
    present = {n['node_id'] for n in nodes}
    for a, b in MB_EDGES:
        if nid('MB', f, a) in present and nid('MB', f, b) in present:
            add_arc(nid('MB', f, a), nid('MB', f, b), 'corridor')
    if f == 'B':  # basement: only the cores are modelled; join them through the halls
        pass
for f, k, t, x, y, d, links in MB_EXTRA:
    add_node('MB', f, k, t, x, y, d, 'digitized' if f == 3 else 'estimated')
    for l in links:
        add_arc(nid('MB', f, k), nid('MB', f, l), 'corridor')

for f in PAB_FLOORS:
    src = 'PAB-1 template' if f != 1 else 'digitized'
    for k, (t, x, y, d) in PAB_NODES.items():
        add_node('PAB', f, k, t, x, y, d, src)
    for a, b in PAB_EDGES:
        add_arc(nid('PAB', f, a), nid('PAB', f, b), 'corridor')
for f, k, t, x, y, d, links in PAB_EXTRA:
    add_node('PAB', f, k, t, x, y, d, 'estimated')
    for l in links:
        add_arc(nid('PAB', f, k), nid('PAB', f, l), 'corridor')

# Vertical arcs: stairs between consecutive floors, one elevator arc per pair of floors served
def vertical(b, table, floors_order):
    for k, fl in table.items():
        fl = [f for f in floors_order if f in fl]
        kind = 'elevator' if k.startswith('EL') else 'stairs'
        if kind == 'stairs':
            for f1, f2 in zip(fl, fl[1:]):
                add_arc(nid(b, f1, k), nid(b, f2, k), 'stairs', '', 'per_floor', '1 floor')
        else:
            for i, f1 in enumerate(fl):
                for f2 in fl[i + 1:]:
                    add_arc(nid(b, f1, k), nid(b, f2, k), 'elevator', '', 'per_floor', '')
vertical('MB', MB_VERTICAL, MB_FLOORS)
vertical('PAB', PAB_VERTICAL, [0, 1, 2, 3, 4])

# Basement: link the cores through one hall node
add_node('MB', 'B', 'HALL', 'junction', 1650, 1300, 'Basement hall (to digitize from MB-B-1)', 'estimated')
for k in ('MSW', 'MSE', 'ELW', 'ELE'):
    add_arc(nid('MB', 'B', 'HALL'), nid('MB', 'B', k), 'corridor')

# Bridge and outdoor links (lengths to measure)
add_arc('MB3-BR', 'PAB1-BR', 'bridge', 30, 'placeholder', 'Measure on site (checklist task 23)')
for nid_, d in [('OUT-MB', 'Outside MB main entrance'), ('OUT-PAB', 'Outside PAB main entrance'),
                ('PARK-N', 'Triangle park, entrance nearest campus'), ('PARK-S', 'Triangle park, far entrance')]:
    nodes.append(dict(node_id=nid_, building='Outdoor', floor='', level=0, type='outdoor', x_px='', y_px='',
                      sheet='', coord_source='to measure (Google Maps)', description=d))
add_arc('MB1-ENT', 'OUT-MB', 'entrance', 5, 'placeholder', 'Door + steps; add security delay')
add_arc('PAB0-ENT', 'OUT-PAB', 'entrance', 5, 'placeholder', 'Door + security delay')
add_arc('OUT-MB', 'OUT-PAB', 'outdoor', 120, 'placeholder', 'Measure with Google Maps distance tool')
add_arc('OUT-PAB', 'PARK-N', 'outdoor', 60, 'placeholder', 'Measure with Google Maps distance tool')
add_arc('PARK-N', 'PARK-S', 'park', 150, 'placeholder', 'Snake path; measure on site')
add_arc('OUT-MB', 'PARK-N', 'outdoor', 150, 'placeholder', 'Measure with Google Maps distance tool')

for name, rows in (('nodes.csv', nodes), ('arcs.csv', arcs)):
    with open(os.path.join(OUT, name), 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
print(len(nodes), 'nodes,', len(arcs), 'arcs')
