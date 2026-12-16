import cv2, numpy as np, sys, os, glob
src, out = sys.argv[1], sys.argv[2]
W, H = 2970, 2100  # A-series sheet ratio, ~10 px per mm of an A3 print
def order(p):
    s = p.sum(1); d = np.diff(p, axis=1).ravel()
    return np.array([p[s.argmin()], p[d.argmin()], p[s.argmax()], p[d.argmax()]], np.float32)
OVERRIDE = {  # sheet corners (TL, TR, BR, BL) set by hand where auto-detection caught the wall
    'MB-B-1': [[446, 475], [3816, 518], [3816, 2894], [380, 2888]],
    'MB-1-1': [[95, 265], [3816, 274], [3758, 2868], [130, 2880]],
    'MB-2-2': [[29, 196], [3922, 173], [3894, 2915], [29, 2943]],
}
for f in sorted(glob.glob(os.path.join(src, '*', '*.jpg'))):
    im = cv2.imread(f)
    sm = cv2.resize(im, None, fx=0.25, fy=0.25)
    hsv = cv2.cvtColor(sm, cv2.COLOR_BGR2HSV)
    mask = ((hsv[..., 1] < 45) & (hsv[..., 2] > 150)).astype(np.uint8) * 255
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
    cs, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    c = max(cs, key=cv2.contourArea)
    hull = cv2.convexHull(c)
    quad = None
    for eps in np.linspace(0.01, 0.08, 15):
        a = cv2.approxPolyDP(hull, eps * cv2.arcLength(hull, True), True)
        if len(a) == 4: quad = a.reshape(4, 2); break
    if quad is None:
        x, y, w, h = cv2.boundingRect(c); quad = np.array([[x, y], [x+w, y], [x+w, y+h], [x, y+h]])
    q = order(quad.astype(np.float32) * 4)
    key = os.path.basename(f)[:-4]
    if key in OVERRIDE: q = np.float32(OVERRIDE[key])
    M = cv2.getPerspectiveTransform(q, np.float32([[0, 0], [W, 0], [W, H], [0, H]]))
    r = cv2.warpPerspective(im, M, (W, H))
    name = os.path.basename(f).replace('.jpg', '')
    cv2.imwrite(os.path.join(out, name + '-rect.jpg'), r, [cv2.IMWRITE_JPEG_QUALITY, 90])
    # gridded copy for reading coordinates: line every 100 px, label every 500
    g = r.copy()
    for x in range(0, W, 100):
        cv2.line(g, (x, 0), (x, H), (255, 160, 0) if x % 500 else (230, 60, 0), 1 if x % 500 else 2)
    for y in range(0, H, 100):
        cv2.line(g, (0, y), (W, y), (255, 160, 0) if y % 500 else (230, 60, 0), 1 if y % 500 else 2)
    for x in range(0, W, 500):
        for y in range(0, H, 500):
            cv2.putText(g, f'{x},{y}', (x + 4, y + 28), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (200, 0, 200), 2)
    cv2.imwrite(os.path.join(out, name + '-grid.jpg'), g, [cv2.IMWRITE_JPEG_QUALITY, 85])
    print(name, q.astype(int).tolist())
