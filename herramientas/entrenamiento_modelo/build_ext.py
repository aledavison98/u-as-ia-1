# Recortes estilo app (uña centrada, punta hacia arriba) desde el dataset CC0 de vpapenko
import numpy as np, glob, os, cv2, sys
IMG='/home/claude/data_ext/vp/images/'; LAB='/home/claude/data_ext/vp/labels/'
X=[];Y=[];R=[];C=[];F=[];P=[]; ids=[]
names=sorted(os.listdir(IMG)); rng=np.random.RandomState(1)
def skinfrac(img, x, y, ux, uy, L, w):
    tot=0; sk=0
    for t in np.linspace(.6, 1.6, 9):
        for s in np.linspace(-.3, .3, 5):
            px=int(x+ux*t*L - uy*s*w); py=int(y+uy*t*L + ux*s*w)
            if 0<=px<img.shape[1] and 0<=py<img.shape[0]:
                b,g,r=[int(v) for v in img[py,px]]; tot+=1; sk+= (r>60 and r>g>=b*0.9 and r-b>15)
    return sk/max(tot,1)
for ii,n in enumerate(names):
    img=cv2.imread(IMG+n); lab=cv2.imread(LAB+n, cv2.IMREAD_GRAYSCALE)
    if img is None or lab is None: continue
    if lab.shape!=img.shape[:2]: lab=cv2.resize(lab,(img.shape[1],img.shape[0]),interpolation=cv2.INTER_NEAREST)
    m=(lab>127).astype(np.uint8)
    nc,cc,stats,cent=cv2.connectedComponentsWithStats(m)
    for j in range(1,nc):
        if stats[j,4] < 150: continue
        ys,xs=np.nonzero(cc==j); pts=np.stack([xs,ys],1).astype(float); mu=pts.mean(0); q=pts-mu
        ev,evec=np.linalg.eigh(np.cov(q.T)); ax=evec[:,1]; L=4*np.sqrt(ev[1]); w=4*np.sqrt(ev[0])
        # la punta va hacia donde NO sigue el dedo (menos piel)
        a=skinfrac(img,mu[0],mu[1],ax[0],ax[1],L/2,w); b=skinfrac(img,mu[0],mu[1],-ax[0],-ax[1],L/2,w)
        if a>b: ax=-ax
        for rep in range(3):
            Sz=w*rng.uniform(2.7,3.3); th=np.arctan2(ax[1],ax[0]); jit=rng.uniform(-.12,.12,2)*w
            cx,cy=mu+jit
            # matriz: centro -> (64,64), eje de la uña -> arriba
            ang=-(th+np.pi/2); k=128/Sz; ca,sa=np.cos(ang),np.sin(ang)
            M=np.array([[ca*k,-sa*k,64-(ca*k*cx-sa*k*cy)],[sa*k,ca*k,64-(sa*k*cx+ca*k*cy)]])
            ci=cv2.warpAffine(img,M,(128,128),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
            cm=cv2.warpAffine((cc==j).astype(np.uint8)*255,M,(128,128),flags=cv2.INTER_LINEAR)
            X.append(ci[...,::-1]); Y.append((cm>127).astype(np.uint8)); R.append((cm>127).astype(np.uint8)); C.append(30+int(ii%5==0)); F.append(0); P.append(0); ids.append(ii)
X=np.array(X,np.uint8);Y=np.array(Y,np.uint8);R=np.array(R,np.uint8)
np.savez_compressed('ext.npz',X=X,Y=Y,R=R,C=np.array(C),F=np.array(F),P=np.array(P))
print('recortes',len(X),'prueba (C=31)',int((np.array(C)==31).sum()))
import PIL.Image as I; s=np.concatenate([np.concatenate([X[i],np.repeat(Y[i][...,None]*255,3,2)],1) for i in range(0,min(len(X),48),3)],0)
I.fromarray(s[:2048]).save('ext_sample.png')
