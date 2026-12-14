import numpy as np, torch, torch.nn as nn, torch.nn.functional as Fn, sys, math, colorsys
from onnx2torch import convert
import onnx
torch.manual_seed(0); np.random.seed(0)
mode=sys.argv[1]  # 'hold1' entrena con clip1, prueba en clip2 | 'hold2' | 'all'
EP=int(sys.argv[2]) if len(sys.argv)>2 else 10
d=np.load('train/data2.npz'); X,Y,R,C,F,P=d['X'],d['Y'],d['R'],d['C'],d['F'],d['P']
if mode=='hold1': tr=C==0; te=C==1
elif mode=='hold2': tr=C==1; te=C==0
else: tr=np.ones(len(C),bool); te=C==1
net=convert(onnx.load('site/nail_seg.onnx'))
def fwd(x):  # x: B,3,128,128 en [0,1] -> probabilidad
    o=net((x-.5)/.5)
    return o if o.ndim==4 else o.unsqueeze(1)
COL=[(215,170,150),(235,200,185),(250,250,250),(30,30,30),(40,90,220),(60,170,90),(140,70,190),(240,100,160),(200,40,40),(230,190,60),(120,60,40),(180,180,190)]
def recolor(img,mask):
    c=np.array(COL[np.random.randint(len(COL))],float)*np.random.uniform(.85,1.1,3)
    lum=img.astype(float).mean(-1,keepdims=True); l0=lum[mask>0].mean() if mask.sum() else 100
    sh=(lum/max(l0,1))**.8
    out=img.astype(float).copy(); m=mask[...,None]>0
    out=np.where(m,np.clip(c*sh,0,255),out); return out
def aug(i,rng_train=True):
    x=X[i].astype(float); y=Y[i]; r=R[i]
    if rng_train and np.random.rand()<.7: x=recolor(x,r)
    x=torch.tensor(x/255.,dtype=torch.float32).permute(2,0,1)[None]; y=torch.tensor(y,dtype=torch.float32)[None,None]
    if rng_train:
        a=math.radians(np.random.uniform(-25,25)); s=np.random.uniform(.88,1.12); fl=-1 if np.random.rand()<.5 else 1
        th=torch.tensor([[math.cos(a)/s*fl,-math.sin(a)/s,np.random.uniform(-.08,.08)],[math.sin(a)/s*fl,math.cos(a)/s,np.random.uniform(-.08,.08)]],dtype=torch.float32)[None]
        gr=Fn.affine_grid(th,x.shape,align_corners=False); x=Fn.grid_sample(x,gr,padding_mode='border',align_corners=False); y=(Fn.grid_sample(y,gr,align_corners=False)>.5).float()
        x=x*np.random.uniform(.6,1.25)+np.random.uniform(-.08,.08); x=x.clamp(0,1)**np.random.uniform(.75,1.3)
        if np.random.rand()<.4: x=Fn.avg_pool2d(x,3,1,1)
        x=(x+torch.randn_like(x)*np.random.uniform(0,.03)).clamp(0,1)
    return x[0],y[0]
def iou_eval(idx,base=False):
    net.eval(); res=[]
    with torch.no_grad():
        for i in idx:
            x,y=aug(i,False); p=(fwd(x[None])[0,0]>.38).float(); yy=y[0]
            res.append(((p*yy).sum()/((p+yy).clamp(0,1).sum()+1e-6)).item())
    return np.mean(res)
tri=np.nonzero(tr)[0]; tei=np.nonzero(te)[0]
print('IoU base (modelo original) en prueba:',round(iou_eval(tei),3), 'entrenamiento:',round(iou_eval(tri[::4]),3))
opt=torch.optim.Adam(net.parameters(),lr=1.5e-4)
for ep in range(EP):
    net.train(); np.random.shuffle(tri); tot=0
    for k in range(0,len(tri),16):
        b=[aug(i) for i in tri[k:k+16]]; x=torch.stack([q[0] for q in b]); y=torch.stack([q[1] for q in b])
        p=fwd(x).clamp(1e-5,1-1e-5)
        bce=Fn.binary_cross_entropy(p,y); inter=(p*y).sum((1,2,3)); dice=1-(2*inter+1)/(p.sum((1,2,3))+y.sum((1,2,3))+1)
        loss=bce+dice.mean(); opt.zero_grad(); loss.backward(); opt.step(); tot+=loss.item()
    print('ep',ep+1,'loss',round(tot/(len(tri)/16),3),'IoU prueba',round(iou_eval(tei),3),flush=True)
if mode=='all':
    net.eval(); torch.onnx.export(net,torch.zeros(1,3,128,128),'nail_seg_ft2.onnx',input_names=['image'],output_names=['probabilities'],opset_version=13,dynamo=False)
    print('exportado')
