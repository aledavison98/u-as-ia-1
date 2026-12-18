# Entrenamiento a 192×192. modo 'thumb' (solo pulgar, parte de v3b) o 'all' (4 dedos, parte de v5)
import numpy as np, torch, torch.nn.functional as Fn, sys, math, time, onnx
from onnx2torch import convert
MODE, INIT, OUT, EP = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]); PER = int(sys.argv[5]) if len(sys.argv) > 5 else 0
torch.manual_seed(0); np.random.seed(0); torch.set_num_threads(2); N = int(__import__('os').environ.get('NS', '192'))
def up(a, nearest=False):
    if a.shape[1] == N: return a
    t = torch.tensor(a, dtype=torch.float32)
    if t.ndim == 4: t = t.permute(0, 3, 1, 2); o = Fn.interpolate(t, size=(N, N), mode='area' if t.shape[-1] > N else 'bilinear'); return o.permute(0, 2, 3, 1).round().clamp(0, 255).numpy().astype(np.uint8)
    o = Fn.interpolate(t[:, None], size=(N, N), mode='bilinear', align_corners=False)[:, 0]; return (o > .5).numpy().astype(np.uint8)
a = np.load('data3.npz'); b = np.load('ext.npz'); g = np.load('rf192_all.npz') if N == 192 else np.load('rf.npz'); pp = dict(np.load('purple.npz')); keep = np.isin(pp['C'], [60, 61, 62, 63, 64, 67, 69]); pp = {k: v[keep] for k, v in pp.items()}; HOLD = 69   # videos con fondo de jeans: etiquetas malas, fuera
own = np.nonzero(a['F'] == 0)[0] if MODE == 'thumb' else np.arange(len(a['X']))
XO, YO = up(a['X'][own]), up(a['Y'][own]); CO = a['C'][own]
eb = np.arange(len(b['X'])); XE, YE, CE = up(b['X']), up(b['Y']), b['C']
if MODE == 'thumb':
    t = dict(np.load('rf192_thumb.npz')); t['X'] = np.concatenate([up(t['X'][k:k + 500]) for k in range(0, len(t['X']), 500)]); t['Y'] = np.concatenate([up(t['Y'][k:k + 500]) for k in range(0, len(t['Y']), 500)]); gi = np.random.choice(np.nonzero(g['C'] < 50)[0], 3000, replace=False)
    X = np.concatenate([t['X'], g['X'][gi], XO, XE]); Y = np.concatenate([t['Y'], g['Y'][gi], YO, YE])
    C = np.concatenate([t['C'] + 100, g['C'][gi], CO, CE]); del t
    TEST = {'pulgares nuevos': np.nonzero(C >= 150)[0], 'tus pulgares': np.nonzero(C < 30)[0][::3]}
    TR = np.concatenate([np.nonzero((C >= 100) & (C < 150))[0], np.nonzero((C >= 40) & (C < 50))[0], np.nonzero(C < 30)[0].repeat(3), np.nonzero(C == 30)[0]])
else:
    X = np.concatenate([g['X'], XO, XE, pp['X']]); Y = np.concatenate([g['Y'], YO, YE, pp['Y']]); C = np.concatenate([g['C'], CO, CE, pp['C']])
    TEST = {'uñas nuevas (roboflow)': np.nonzero((C >= 50) & (C < 60))[0], 'video pintado no visto': np.nonzero(C == HOLD)[0][::2], 'manos nuevas': np.nonzero(C == 31)[0], 'tus videos': np.nonzero(C < 30)[0][::6]}
    TR = np.concatenate([np.nonzero((C >= 40) & (C < 50))[0], np.nonzero(C < 30)[0], np.nonzero(C == 30)[0], np.nonzero((C >= 60) & (C != HOLD))[0]])
del g, a, b, pp
print(MODE, 'recortes', len(X), 'entreno', len(TR), {k: len(v) for k, v in TEST.items()}, flush=True)
net = convert(onnx.load(INIT))
def fwd(x): o = net((x - .5) / .5); return o if o.ndim == 4 else o.unsqueeze(1)
COL = [(215,170,150),(235,200,185),(250,250,250),(30,30,30),(40,90,220),(60,170,90),(140,70,190),(240,100,160),(200,40,40),(230,190,60),(120,60,40),(180,180,190)]
def recolor(img, mask):
    c = np.array(COL[np.random.randint(len(COL))], float) * np.random.uniform(.85, 1.1, 3)
    lum = img.mean(-1, keepdims=True); l0 = lum[mask > 0].mean() if mask.sum() else 100
    return np.where(mask[..., None] > 0, np.clip(c * (lum / max(l0, 1)) ** .8, 0, 255), img)
def darkskin(img, mask):
    k = np.random.uniform(.32, .8); tint = np.array([1, .88, .78]) * np.random.uniform(.95, 1.05, 3)
    nail = mask[..., None] > 0; soft = np.where(nail, np.random.uniform(.85, 1.0), k)
    return np.clip(img * np.where(nail, 1, tint) * soft, 0, 255)
def aug(i):
    x = X[i].astype(float); y = Y[i]
    if np.random.rand() < (.8 if C[i] >= 60 else .35): x = recolor(x, y)
    if np.random.rand() < .35: x = darkskin(x, y)
    x = torch.tensor(x / 255., dtype=torch.float32).permute(2, 0, 1)[None]; yy = torch.tensor(y, dtype=torch.float32)[None, None]
    an = math.radians(np.random.uniform(-25, 25)); s = np.random.uniform(.8, 1.2); fl = -1 if np.random.rand() < .5 else 1
    sq = np.random.uniform(.75, 1.0) if MODE == 'thumb' and np.random.rand() < .5 else 1     # pulgar de lado: la uña se ve más angosta
    th = torch.tensor([[math.cos(an) / s * fl / sq, -math.sin(an) / s, np.random.uniform(-.1, .1)], [math.sin(an) / s * fl, math.cos(an) / s, np.random.uniform(-.1, .1)]], dtype=torch.float32)[None]
    gr = Fn.affine_grid(th, x.shape, align_corners=False); x = Fn.grid_sample(x, gr, padding_mode='border', align_corners=False); yy = (Fn.grid_sample(yy, gr, align_corners=False) > .5).float()
    x = x * np.random.uniform(.6, 1.25) + np.random.uniform(-.08, .08); x = x.clamp(0, 1) ** np.random.uniform(.75, 1.3)
    if np.random.rand() < .3: x = Fn.avg_pool2d(x, 3, 1, 1)
    if np.random.rand() < .25: x = Fn.interpolate(Fn.interpolate(x, scale_factor=np.random.uniform(.35, .7), mode='bilinear'), size=(N, N), mode='bilinear')   # foto borrosa / cámara mala
    x = (x + torch.randn_like(x) * np.random.uniform(0, .03)).clamp(0, 1)
    return x[0], yy[0]
def iou(idx):
    net.eval(); res = []
    with torch.no_grad():
        for k in range(0, len(idx), 32):
            ii = idx[k:k + 32]; x = torch.tensor(X[ii] / 255., dtype=torch.float32).permute(0, 3, 1, 2)
            p = (fwd(x)[:, 0] > .38).float(); y = torch.tensor(Y[ii], dtype=torch.float32)
            res += ((p * y).sum((1, 2)) / ((p + y).clamp(0, 1).sum((1, 2)) + 1e-6)).tolist()
    return round(float(np.mean(res)), 3)
def report(tag): r = {k: iou(v) for k, v in TEST.items()}; print(tag, r, flush=True); return r
import os
CK = f'ckpt_{MODE}{N}.pt'; opt = torch.optim.Adam(net.parameters(), lr=1e-4); steps = EP * ((PER or len(TR)) // 16); st = 0; ep0 = 0; bk = list(TEST)[0]
if os.path.exists(CK):
    ck = torch.load(CK, weights_only=False); net.load_state_dict(ck['net']); opt.load_state_dict(ck['opt']); st, ep0, best = ck['st'], ck['ep'], ck['best']; np.random.seed(ep0)
    print('sigo desde la vuelta', ep0, best, flush=True)
else: best = report('ANTES')
for ep in range(ep0, EP):
    net.train(); tri = np.random.permutation(TR)[:PER or len(TR)]; tot = 0; t0 = time.time()
    for k in range(0, len(tri) - 15, 16):
        for gq in opt.param_groups: gq['lr'] = 1e-5 + 9e-5 * .5 * (1 + math.cos(math.pi * st / steps))
        st += 1
        bb = [aug(i) for i in tri[k:k + 16]]; x = torch.stack([q[0] for q in bb]); y = torch.stack([q[1] for q in bb])
        p = fwd(x).clamp(1e-5, 1 - 1e-5); inter = (p * y).sum((1, 2, 3))
        loss = Fn.binary_cross_entropy(p, y) + (1 - (2 * inter + 1) / (p.sum((1, 2, 3)) + y.sum((1, 2, 3)) + 1)).mean()
        opt.zero_grad(); loss.backward(); opt.step(); tot += loss.item()
        if k and k % 3200 == 0: print(' ..', k, len(tri), round(tot / (k / 16), 3), round(time.time() - t0), 's', flush=True)
    r = report(f'ép {ep + 1}')
    if r[bk] >= best[bk]:
        best = r; net.eval(); torch.onnx.export(net, torch.zeros(2, 3, N, N), OUT, input_names=['image'], output_names=['probabilities'], opset_version=13, dynamo=False, dynamic_axes={'image': {0: 'n'}, 'probabilities': {0: 'n'}})
        print('  guardado', OUT, flush=True)
    torch.save({'net': net.state_dict(), 'opt': opt.state_dict(), 'st': st, 'ep': ep + 1, 'best': best}, CK + '.tmp'); os.replace(CK + '.tmp', CK)
print('listo', best, flush=True)
