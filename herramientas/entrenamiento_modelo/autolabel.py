# Marca automática de uñas pintadas (morado oscuro) en los videos limpios de Rambo, usando los puntos de la mano de su telemetría
import json, glob, cv2, numpy as np, sys, os
R = '/home/claude/u-as-ia-1/'
vids = sorted(glob.glob(R + 'video49858267785650542*.mp4'))
tels = sorted(glob.glob(R + 'telemetria_2026-12-18_16-4*.json') + glob.glob(R + 'telemetria_2026-12-18_16-5*.json'))
FW = [.165, .125, .130, .118, .100]; TIP = [4, 8, 12, 16, 20]; DIP = [3, 7, 11, 15, 19]
def purple(img):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV); h, s, v = hsv[..., 0].astype(int) * 2, hsv[..., 1] / 255., hsv[..., 2] / 255.
    m = (((h >= 255) & (h <= 345)) & (s > .1) & (v < .8)) | (((h >= 255) | (h <= 5)) & (s > .2) & (v < .35)) | ((v < .32) & (s > .25) & ((h >= 220) | (h <= 10)))
    return m.astype(np.uint8)
def frames_of(v):
    cap = cv2.VideoCapture(v); out = []
    while True:
        ok, f = cap.read()
        if not ok: break
        out.append(f)
    return out, cap.get(cv2.CAP_PROP_FPS) or 30
def tel_frames(t):
    d = json.load(open(t)); fr = [x for x in d['frames'] if x.get('hands')]; t0 = d['frames'][0]['t'] if d['frames'] else 0
    return [(x['t'] - t0, x['hands'][0]) for x in fr]
X, Y, C, vis = [], [], [], []
used = set()
for vi, v in enumerate(vids):
    F, fps = frames_of(v); H, W = F[0].shape[:2]
    best = None
    for t in tels:
        if t in used: continue
        TF = tel_frames(t); sc = []
        for (tt, h) in TF[::8]:
            k = int(round(tt * fps));
            if k >= len(F): continue
            m = purple(F[k]); lm = h['lm']; S = np.hypot((lm[9][0] - lm[0][0]) * W, (lm[9][1] - lm[0][1]) * H)
            for fi in range(1, 5):
                x, y = int(lm[TIP[fi]][0] * W), int(lm[TIP[fi]][1] * H); r = int(.12 * S)
                sc.append(m[max(0, y - r):y + r, max(0, x - r):x + r].mean() if 0 <= x < W and 0 <= y < H else 0)
        s = np.mean(sc) if sc else 0
        if best is None or s > best[0]: best = (s, t)
    print(os.path.basename(v), 'mejor telemetría', os.path.basename(best[1]) if best else None, 'puntaje %.3f' % (best[0] if best else 0), flush=True)
    if not best or best[0] < .08: continue
    used.add(best[1]); TF0 = tel_frames(best[1]); nn = 0
    def score(off):
        sc = []
        for (tt, h) in TF0[::6]:
            k = int(round((tt + off) * fps))
            if not (0 <= k < len(F)): continue
            m = purple(F[k]); lm = h['lm']; S = np.hypot((lm[9][0] - lm[0][0]) * W, (lm[9][1] - lm[0][1]) * H)
            for fi in range(1, 5):
                x, y = int(lm[TIP[fi]][0] * W), int(lm[TIP[fi]][1] * H); r = max(2, int(.07 * S))
                sc.append(m[max(0, y - r):y + r, max(0, x - r):x + r].mean() if 0 <= x < W and 0 <= y < H else 0)
        return np.mean(sc) if sc else 0
    offs = np.arange(-.6, .61, .05); scs = [score(o) for o in offs]; off = offs[int(np.argmax(scs))]
    print('  desfase %.2fs puntaje %.3f' % (off, max(scs)), flush=True)
    if max(scs) < .15: continue
    TF = [(tt + off, h) for tt, h in TF0]
    for (tt, h) in TF:
        k = int(round(tt * fps))
        if k >= len(F): continue
        img = F[k]; m = purple(img); lm = np.array([[p[0] * W, p[1] * H] for p in h['lm']]); S = np.hypot(*(lm[9] - lm[0]))
        for fi in range(5):
            tip, dip = lm[TIP[fi]], lm[DIP[fi]]; d = tip - dip; L = np.hypot(*d)
            if L < 5: continue
            ax = d / L; wg = FW[fi] * S
            for rep, Szk in enumerate((2.8, 2.05)):
                Sz = Szk * wg; c = tip - ax * .25 * L     # centro un poco antes de la punta (como la app)
                th = np.arctan2(ax[1], ax[0]); ang = -(th + np.pi / 2); kk = 128 / Sz; ca, sa = np.cos(ang), np.sin(ang)
                M = np.array([[ca * kk, -sa * kk, 64 - (ca * kk * c[0] - sa * kk * c[1])], [sa * kk, ca * kk, 64 - (sa * kk * c[0] + ca * kk * c[1])]])
                ci = cv2.warpAffine(img, M, (128, 128), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REFLECT)
                cm = cv2.warpAffine(m * 255, M, (128, 128), flags=cv2.INTER_LINEAR) > 127
                cm = cv2.morphologyEx(cm.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
                n, lab, st, cen = cv2.connectedComponentsWithStats(cm)
                if n < 2: continue
                # mancha más cercana a donde debe estar la uña (arriba del centro del recorte)
                j = min(range(1, n), key=lambda q: np.hypot(cen[q][0] - 64, cen[q][1] - 52) - .002 * st[q][4])
                area = st[j][4]; wpx = 128 / Szk
                if not (.25 * wpx * wpx < area < 2.0 * wpx * wpx) or np.hypot(cen[j][0] - 64, cen[j][1] - 52) > .9 * wpx: continue
                mk = (lab == j).astype(np.uint8)
                mk = cv2.morphologyEx(mk, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
                # rellenar huecos (brillo de la uña)
                ff = mk.copy() * 255; h2, w2 = ff.shape; fl = np.zeros((h2 + 2, w2 + 2), np.uint8); inv = ff.copy(); cv2.floodFill(inv, fl, (0, 0), 255); mk = ((ff | cv2.bitwise_not(inv)) > 0).astype(np.uint8)
                # la uña es convexa: el contorno exterior rellena los brillos (reflejos) que el color no agarró
                cs, _ = cv2.findContours(mk, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                if not cs: continue
                hull = cv2.convexHull(max(cs, key=cv2.contourArea)); mk = np.zeros_like(mk); cv2.fillPoly(mk, [hull], 1)
                if mk[0].sum() + mk[-1].sum() + mk[:, 0].sum() + mk[:, -1].sum() > 12: continue      # toca los bordes: es fondo, no uña
                xs = np.nonzero(mk.any(0))[0]
                if len(xs) == 0 or (xs[-1] - xs[0]) < .62 * wpx * (.75 if fi == 0 else 1): continue      # media uña (brillo blanco sin marcar): se descarta
                X.append(ci[..., ::-1]); Y.append(mk); C.append(60 + vi); nn += 1
                if len(vis) < 48 and rep == 0 and np.random.rand() < .08: vis.append((ci, mk))
    print('  recortes', nn, flush=True)
X = np.array(X, np.uint8); Y = np.array(Y, np.uint8); C = np.array(C)
np.savez_compressed('/home/claude/work/train8/purple.npz', X=X, Y=Y, C=C)
tiles = [np.concatenate([a, np.where(b[..., None] > 0, np.array([0, 255, 0], np.uint8), a // 2)], 1) for a, b in vis[:48]]
if tiles:
    rows = [np.concatenate(tiles[i:i + 6], 1) for i in range(0, len(tiles) - 5, 6)]
    cv2.imwrite('/home/claude/work/train8/purple_sample.jpg', np.concatenate(rows, 0))
print('total', len(X))
