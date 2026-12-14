import json,glob,base64,io,numpy as np
from PIL import Image
from scipy import ndimage as ndi
X=[];Y=[];F=[];C=[];P=[];R=[]
for ci,tag in enumerate(['tr1','tr2']):
    for f in sorted(glob.glob(f'clips/{tag}/segs_*.json')):
        d=json.load(open(f))
        for fi,v in d.items():
            im=np.array(Image.open(io.BytesIO(base64.b64decode(v['crop'].split(',')[1]))).convert('RGB').resize((128,128)))
            i=im.astype(int); r,g,b=i[...,0],i[...,1],i[...,2]
            m=(r>90)&(g<.5*r)&(b<.55*r)
            m=ndi.binary_closing(m,iterations=2); m=ndi.binary_fill_holes(m)
            lab,n=ndi.label(m)
            if n==0: continue
            # componente más cercana al centro con área razonable
            best=None
            for k in range(1,n+1):
                a=(lab==k).sum()
                if a<250: continue
                cy,cx=ndi.center_of_mass(lab==k); dd=np.hypot(cx-64,cy-64)
                if best is None or dd<best[0]: best=(dd,k)
            if best is None or best[0]>45: continue
            red=(lab==best[1]); pr=np.array(v['prob'],dtype=np.float32).reshape(128,128)/255.
            pm=pr>.38; pl,pn=ndi.label(pm); keep=np.zeros_like(pm)
            for k in range(1,pn+1):
                if (red&(pl==k)).sum()>40: keep|=(pl==k)
            U=ndi.binary_fill_holes(red|keep)
            R.append(red.astype(np.uint8));X.append(im);Y.append(U.astype(np.uint8));P.append((pr>.38).astype(np.uint8));F.append(int(fi));C.append(ci)
X=np.array(X);Y=np.array(Y);F=np.array(F);C=np.array(C);P=np.array(P)
print(X.shape,Y.mean(),np.bincount(F),np.bincount(C))
np.savez_compressed('train/data.npz',X=X,Y=Y,F=F,C=C,P=P,R=np.array(R))
