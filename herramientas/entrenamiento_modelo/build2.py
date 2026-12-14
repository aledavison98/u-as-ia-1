import json,glob,base64,io,numpy as np
from PIL import Image
from scipy import ndimage as ndi
d=np.load('train/data.npz'); X=list(d['X']);Y=list(d['Y']);R=list(d['R']);C=list(d['C']);F=list(d['F']);P=list(d['P'])
n0=len(X)
for ci in range(1,9):
    for f in sorted(glob.glob(f'clips/nt{ci}/segs_*.json')):
        dd=json.load(open(f))
        for fi,v in dd.items():
            im=np.array(Image.open(io.BytesIO(base64.b64decode(v['crop'].split(',')[1]))).convert('RGB').resize((128,128)))
            pr=np.array(v['prob'],dtype=np.float32).reshape(128,128)/255.
            m=pr>.38; lab,n=ndi.label(m); best=None
            for k in range(1,n+1):
                a=(lab==k).sum()
                if a<300 or a>3200: continue
                cy,cx=ndi.center_of_mass(lab==k); dist=np.hypot(cx-64,cy-64)
                if best is None or dist<best[0]: best=(dist,k)
            if best is None or best[0]>30: continue
            y=ndi.binary_fill_holes(lab==best[1])
            # la uña debe tener buen contraste de probabilidad (máscara segura)
            if pr[y].mean()<.8: continue
            X.append(im);Y.append(y.astype(np.uint8));R.append(y.astype(np.uint8));C.append(10+ci);F.append(int(fi));P.append(y.astype(np.uint8))
print(n0,len(X)-n0,np.bincount(np.array(F)[n0:]))
np.savez_compressed('train/data2.npz',X=np.array(X),Y=np.array(Y),R=np.array(R),C=np.array(C),F=np.array(F),P=np.array(P))
