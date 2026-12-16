"""Align template node coordinates to each floor's sheet and tie sheet scales to one reference per building.

For each sheet, ORB features are matched against the reference sheet (MB-3-1 or PAB-1-1) and a
similarity transform (scale, rotation, shift) is fitted with RANSAC. Template nodes are moved with it,
and the sheet's metres-per-pixel is set to reference_scale / fitted_scale, so only the reference sheet
of each building needs a tape-measured calibration.
"""
import csv, os, cv2, numpy as np
H = os.path.join(os.path.dirname(__file__), '..')
REF = {'MB': 'MB-3-1', 'PAB': 'PAB-1-1'}
orb = cv2.ORB_create(8000)
def feats(sheet):
    im = cv2.imread(os.path.join(H, 'rect', sheet + '-rect.jpg'), 0)
    m = np.zeros_like(im); m[400:2000, 650:2970] = 255
    return orb.detectAndCompute(im, m)
ref_f = {b: feats(s) for b, s in REF.items()}
nodes = list(csv.DictReader(open(os.path.join(H, 'data', 'nodes.csv'))))
scales = list(csv.DictReader(open(os.path.join(H, 'data', 'sheet_scales.csv'))))
fits = {}
for sheet in sorted({n['sheet'] for n in nodes if n['sheet']}):
    b = sheet.split('-')[0]
    if sheet == REF[b]:
        continue
    (k1, d1), (k2, d2) = ref_f[b], feats(sheet)
    m = sorted(cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(d1, d2), key=lambda x: x.distance)[:1500]
    A, inl = cv2.estimateAffinePartial2D(np.float32([k1[x.queryIdx].pt for x in m]),
                                         np.float32([k2[x.trainIdx].pt for x in m]),
                                         method=cv2.RANSAC, ransacReprojThreshold=6)
    fits[sheet] = (A, float(np.hypot(A[0, 0], A[1, 0])), int(inl.sum()))
    print(f'{sheet}: scale {fits[sheet][1]:.3f}, inliers {fits[sheet][2]}')
for n in nodes:
    if n['sheet'] in fits and 'template' in n['coord_source'] and 'aligned' not in n['coord_source']:
        A = fits[n['sheet']][0]
        x, y = float(n['x_px']), float(n['y_px'])
        n['x_px'], n['y_px'] = round(A[0, 0] * x + A[0, 1] * y + A[0, 2]), round(A[1, 0] * x + A[1, 1] * y + A[1, 2])
        n['coord_source'] += ', aligned'
ref_scale = {r['sheet']: float(r['m_per_px']) for r in scales}
for r in scales:
    if r['sheet'] in fits:
        b = r['sheet'].split('-')[0]
        r['m_per_px'] = round(ref_scale[REF[b]] / fits[r['sheet']][1], 5)
        r['source'] = f'derived from {REF[b]}'
        r['notes'] = f'Plan matched to {REF[b]} (scale ratio {fits[r["sheet"]][1]:.3f}); recompute if {REF[b]} changes'
    elif r['sheet'] in REF.values():
        r['notes'] = 'REFERENCE: tape-measure one long corridor and set m_per_px = metres / pixel length'
for name, rows in (('nodes.csv', nodes), ('sheet_scales.csv', scales)):
    with open(os.path.join(H, 'data', name), 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
