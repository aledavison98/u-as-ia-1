import json, glob, math, sys
from PIL import Image, ImageStat
fs = sorted(glob.glob('/home/claude/mama/*.jpg'))
N = [  # (foto, cutícula, punta, ancho, nombre)  coordenadas en la vista de 700 px de alto
 (1,(212,240),(98,383),62,'Red Hearts'),
 (1,(238,363),(115,503),66,'Wine French'),
 (0,(243,432),(272,340),42,'Blue Chrome Cat Eye'),
 (2,(258,300),(400,195),78,'Wine Gold Swirl'),
 (3,(203,360),(130,462),62,'Midnight Star'),
 (4,(263,180),(265,85),40,'Ruby Gold Line'),
 (5,(350,425),(195,505),70,'Burgundy Bloom'),
 (7,(365,360),(430,258),55,'Ruby Chrome Star'),
 (8,(290,400),(350,565),75,'Sky Wave'),
 (9,(322,228),(333,135),43,'Cobalt Star'),
 (10,(355,195),(430,68),62,'Cherry Pop'),
 (12,(180,272),(245,185),50,'Ocean Marble'),
 (12,(310,548),(350,460),48,'Blue Ombre'),
 (13,(270,188),(400,190),50,'Love Line'),
 (15,(345,358),(255,425),55,'Wine Gold Flake'),
 (16,(275,225),(215,338),62,'Navy Flame'),
 (19,(320,280),(280,375),50,'Starry Wine'),
 (20,(265,305),(355,205),60,'Celestial Ruby'),
 (21,(290,262),(395,170),55,'Noir Swirl'),
 (23,(55,445),(112,368),55,'Wine Leopard'),
 (23,(275,378),(325,282),52,'Wine Plaid'),
]
out = []; prev = []
for i, B, T, w, name in N:
    im = Image.open(fs[i]).convert('RGB'); k = im.height / 700
    if w * k < 75: print('fuera (poca resolución):', name); continue   # uña chica en la foto: se vería borrosa
    Bx, By, Tx, Ty, w = B[0]*k, B[1]*k, T[0]*k, T[1]*k, w*k
    L = math.hypot(Tx-Bx, Ty-By); ang = math.degrees(math.atan2(By-Ty, Bx-Tx))  # dirección punta→cutícula
    # girar para que punta→cutícula apunte hacia abajo, centrado en la punta
    oh = min(1200, round(300 * L / w)); s_ = w / 300
    ux, uy = (Bx-Tx)/L, (By-Ty)/L          # eje punta→cutícula
    nx, ny = -uy, ux
    # píxel de salida (X,Y) → entrada: punta + (X-150)*s*n + Y*s*(L/oh/s)*u
    sy = L / oh
    c = im.transform((300, oh), Image.AFFINE, (s_*nx, sy*ux, Tx - 150*s_*nx, s_*ny, sy*uy, Ty - 150*s_*ny), resample=Image.BICUBIC)
    from PIL import ImageOps, ImageEnhance
    c = ImageEnhance.Contrast(c).enhance(1.08); c = ImageEnhance.Color(c).enhance(1.18); c = ImageEnhance.Sharpness(c).enhance(1.3)
    slug = name.lower().replace(' ', '-'); c.save(f'/home/claude/u-as-ia-1/catalog/{slug}.jpg', quality=90)
    m = ImageStat.Stat(c.crop((60, int(oh*.4), 240, int(oh*.9)))).median
    out.append({'id': slug, 'name': name, 'file': slug + '.jpg', 'group': 'art', 'base': '#%02x%02x%02x' % tuple(m)})
    prev.append(c)
json.dump({'designs': out, 'note': 'Diseños propios del salón de la mamá de Rambo (con su permiso).'}, open('/home/claude/u-as-ia-1/catalog.json', 'w'), indent=1)
H = 260; row = Image.new('RGB', (sum(int(p.width*H/p.height)+6 for p in prev), H), 'white'); x = 0
for p in prev: q = p.resize((int(p.width*H/p.height), H)); row.paste(q, (x, 0)); x += q.width + 6
row.save('/tmp/crops.png'); print(len(out))
