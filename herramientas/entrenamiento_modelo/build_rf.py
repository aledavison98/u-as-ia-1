# Recortes estilo app (uña centrada, punta hacia arriba) desde 4 datasets de Roboflow (CC BY 4.0), formato COCO
import numpy as np, json, os, cv2, re, sys
from collections import defaultdict
RF='/home/claude/rf/'; rng=np.random.RandomState(7)
DS=[d for d in sorted(os.listdir(RF)) if d.startswith('x_')]
def skinfrac(img,x,y,ux,uy,L,w):
    tot=sk=0
    for t in np.linspace(.6,1.6,9):
        for s in np.linspace(-.3,.3,5):
            px=int(x+ux*t*L-uy*s*w); py=int(y+uy*t*L+ux*s*w)
            if 0<=px<img.shape[1] and 0<=py<img.shape[0]:
                b,g,r=[int(v) for v in img[py,px]]; tot+=1; sk+=(r>60 and r>g>=b*0.9 and r-b>15)
    return sk/max(tot,1), tot
X=[];Y=[];C=[]
N=192; MODE=sys.argv[1]; CAP={'train':3500,'valid':160} if MODE=='all' else {'train':99999,'valid':400}
THUMB={'x_nail-segmentation.v1i.coco-segmentation':5}
for di,d in enumerate(DS):
    if MODE=='thumb' and d not in THUMB: continue
    for split in ('train','valid'):
        p=RF+d+'/'+split+'/'; f=p+'_annotations.coco.json'
        if not os.path.exists(f): continue
        J=json.load(open(f)); an=defaultdict(list)
        for a in J['annotations']: an[a['image_id']].append(a)
        groups=defaultdict(list)
        for im in J['images']: groups[re.split(r'_(jpg|jpeg|png)\.rf\.',im['file_name'])[0]].append(im)
        keys=list(groups); rng.shuffle(keys); n0=len(X)
        for k in keys:
            if len(X)-n0>=CAP[split]: break
            for im in (groups[k] if MODE=='thumb' and split=='train' else [groups[k][rng.randint(len(groups[k]))]]):
                img=cv2.imread(p+im['file_name'])
                if img is None: continue
                H,W=img.shape[:2]
                for a in an[im['id']]:
                    if MODE=='thumb' and a['category_id']!=THUMB[d]: continue
                    seg=a.get('segmentation')
                    if not seg or not isinstance(seg,list): continue
                    m=np.zeros((H,W),np.uint8)
                    for poly in seg:
                        if len(poly)>=6: cv2.fillPoly(m,[np.array(poly,np.float32).reshape(-1,2).round().astype(np.int32)],1)
                    ys,xs=np.nonzero(m)
                    if len(xs)<120: continue
                    pts=np.stack([xs,ys],1).astype(float); mu=pts.mean(0); ev,evec=np.linalg.eigh(np.cov((pts-mu).T))
                    ax=evec[:,1]; L=4*np.sqrt(ev[1]); w=4*np.sqrt(ev[0])
                    if w<8 or L/w>3.5: continue
                    fa,ta=skinfrac(img,mu[0],mu[1],ax[0],ax[1],L/2,w); fb,tb=skinfrac(img,mu[0],mu[1],-ax[0],-ax[1],L/2,w)
                    if abs(fa-fb)<.15 or min(ta,tb)<20: continue        # no se sabe hacia dónde va el dedo: se descarta
                    if fa>fb: ax=-ax
                    for rep in range(2):
                        Sz=1.05*w*(rng.uniform(1.95,2.3) if rep else rng.uniform(2.6,3.2)); th=np.arctan2(ax[1],ax[0])+rng.uniform(-.1,.1)
                        cx,cy=mu+ax*L*rng.uniform(-.05,.15)+rng.uniform(-.1,.1,2)*w
                        ang=-(th+np.pi/2); kk=N/Sz; ca,sa=np.cos(ang),np.sin(ang)
                        M=np.array([[ca*kk,-sa*kk,N/2-(ca*kk*cx-sa*kk*cy)],[sa*kk,ca*kk,N/2-(sa*kk*cx+ca*kk*cy)]])
                        ci=cv2.warpAffine(img,M,(N,N),flags=cv2.INTER_AREA if kk<1 else cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
                        cm=cv2.warpAffine(m*255,M,(N,N),flags=cv2.INTER_LINEAR)
                        X.append(ci[...,::-1]); Y.append((cm>127).astype(np.uint8)); C.append(40+di if split=='train' else 50+di)
        print(d,split,len(X)-n0,flush=True)
X=np.array(X,np.uint8);Y=np.array(Y,np.uint8);C=np.array(C)
np.savez_compressed(f'/home/claude/work/train5/rf192_{MODE}.npz',X=X,Y=Y,C=C)
import PIL.Image as I; idx=rng.choice(len(X),24,replace=False)
s=np.concatenate([np.concatenate([X[i],np.repeat(Y[i][...,None]*255,3,2)],1) for i in idx],0)
I.fromarray(np.concatenate([s[:N*12],s[N*12:N*24]],1)).save(f'/home/claude/work/train5/rf192_{MODE}.png'); print('total',len(X))
