"""Draw the nodes and corridor arcs of each floor on its rectified plan, for checking and for slides."""
import csv, os, cv2
H = os.path.join(os.path.dirname(__file__), '..')
nodes = {r['node_id']: r for r in csv.DictReader(open(os.path.join(H, 'data', 'nodes.csv')))}
arcs = list(csv.DictReader(open(os.path.join(H, 'data', 'arcs.csv'))))
COL = {'stair': (0, 120, 255), 'elevator': (255, 80, 0), 'junction': (40, 40, 40), 'entrance': (0, 160, 0), 'bridge': (200, 0, 200)}
out = os.path.join(H, 'network_maps'); os.makedirs(out, exist_ok=True)
for sheet in sorted({n['sheet'] for n in nodes.values() if n['sheet']}):
    p = os.path.join(H, 'rect', sheet + '-rect.jpg')
    if sheet == 'SITE-1': p = os.path.join(H, 'rect', 'SITE-1.jpg')
    im = cv2.imread(p)
    if im is None: continue
    im = cv2.addWeighted(im, 0.55, 255 * (im * 0 + 1), 0.45, 0)
    on = {k: n for k, n in nodes.items() if n['sheet'] == sheet and n['x_px']}
    P = lambda n: (int(float(n['x_px'])), int(float(n['y_px'])))
    for a in arcs:
        if a['from_node'] in on and a['to_node'] in on and a['type'] not in ('stairs', 'elevator'):
            cv2.line(im, P(on[a['from_node']]), P(on[a['to_node']]), (0, 0, 220), 4, cv2.LINE_AA)
    for k, n in on.items():
        cv2.circle(im, P(n), 13, COL.get(n['type'], (0, 0, 0)), -1, cv2.LINE_AA)
        cv2.putText(im, k.split('-', 1)[1], (P(n)[0] + 16, P(n)[1] - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 2, cv2.LINE_AA)
    cv2.imwrite(os.path.join(out, sheet + '-network.jpg'), im, [cv2.IMWRITE_JPEG_QUALITY, 85])
    print('drew', sheet, len(on), 'nodes')
