import numpy as np, torch, torch.nn.functional as Fn, sys, math
from onnx2torch import convert
import onnx
torch.manual_seed(0); np.random.seed(0); torch.set_num_threads(2)
EP=int(sys.argv[1]) if len(sys.argv)>1 else 6
a=np.load('data3.npz'); b=np.load('ext.npz'); c=np.load('rf.npz')
X=np.concatenate([a['X'],b['X'],c['X']]); Y=np.concatenate([a['Y'],b['Y'],c['Y']]); R=np.concatenate([a['R'],b['R'],c['Y']]); C=np.concatenate([a['C'],b['C'],c['C']])
EXTW=1
te=C==31; tr=(C!=31)&(C<50); rft=np.nonzero(C>=50)[0][::2]
net=convert(onnx.load('nail_seg_v4c.onnx'))
def fwd(x):
    o=net((x-.5)/.5); return o if o.ndim==4 else o.unsqueeze(1)
COL=[(215,170,150),(235,200,185),(250,250,250),(30,30,30),(40,90,220),(60,170,90),(140,70,190),(240,100,160),(200,40,40),(230,190,60),(120,60,40),(180,180,190)]
def recolor(img,mask):
    c=np.array(COL[np.random.randint(len(COL))],float)*np.random.uniform(.85,1.1,3)
    lum=img.mean(-1,keepdims=True); l0=lum[mask>0].mean() if mask.sum() else 100
    return np.where(mask[...,None]>0,np.clip(c*(lum/max(l0,1))**.8,0,255),img)
def darkskin(img,mask):   # piel más oscura (la uña se queda casi igual): para manos de todos los tonos
    k=np.random.uniform(.32,.8); tint=np.array([1,.88,.78])*np.random.uniform(.95,1.05,3)
    nail=mask[...,None]>0; soft=np.where(nail,np.random.uniform(.85,1.0),k)
    return np.clip(img*np.where(nail,1,tint)*soft,0,255)
def aug(i,train=True):
    x=X[i].astype(float); y=Y[i]; r=R[i]
    if train and C[i]<30 and np.random.rand()<.6: x=recolor(x,r)
    if train and np.random.rand()<.45: x=darkskin(x,y)
    x=torch.tensor(x/255.,dtype=torch.float32).permute(2,0,1)[None]; yy=torch.tensor(y,dtype=torch.float32)[None,None]
    if train:
        an=math.radians(np.random.uniform(-25,25)); s=np.random.uniform(.85,1.15); fl=-1 if np.random.rand()<.5 else 1
        th=torch.tensor([[math.cos(an)/s*fl,-math.sin(an)/s,np.random.uniform(-.1,.1)],[math.sin(an)/s*fl,math.cos(an)/s,np.random.uniform(-.1,.1)]],dtype=torch.float32)[None]
        gr=Fn.affine_grid(th,x.shape,align_corners=False); x=Fn.grid_sample(x,gr,padding_mode='border',align_corners=False); yy=(Fn.grid_sample(yy,gr,align_corners=False)>.5).float()
        x=x*np.random.uniform(.6,1.25)+np.random.uniform(-.08,.08); x=x.clamp(0,1)**np.random.uniform(.75,1.3)
        if np.random.rand()<.4: x=Fn.avg_pool2d(x,3,1,1)
        x=(x+torch.randn_like(x)*np.random.uniform(0,.03)).clamp(0,1)
    return x[0],yy[0]
def iou(idx,dark=False):
    net.eval(); res=[]
    with torch.no_grad():
        for i in idx:
            x=X[i].astype(float)
            if dark: x=np.clip(x*np.where(Y[i][...,None]>0,1,np.array([.45,.40,.36])),0,255)
            x=torch.tensor(x/255.,dtype=torch.float32).permute(2,0,1)[None]
            p=(fwd(x)[0,0]>.38).float(); yy=torch.tensor(Y[i],dtype=torch.float32)
            res.append(((p*yy).sum()/((p+yy).clamp(0,1).sum()+1e-6)).item())
    return round(float(np.mean(res)),3)
tei=np.nonzero(te)[0]; own=np.nonzero(C<30)[0][::6]
print('ANTES  roboflow prueba:',iou(rft),'| manos nuevas (fotos de prueba):',iou(tei),'| con piel oscura:',iou(tei,True),'| tus videos:',iou(own),'| tus videos piel oscura:',iou(own,True),flush=True)
tri=np.nonzero(tr)[0]; tri=np.concatenate([tri,np.nonzero(C<30)[0]])   # tus videos cuentan doble
opt=torch.optim.Adam(net.parameters(),lr=1e-4)
for ep in range(EP):
    net.train(); np.random.shuffle(tri); tot=0
    for g in opt.param_groups: g['lr']=1e-4*(.5**ep)
    import time; t0=time.time()
    for k in range(0,len(tri),16):
        if k==160: print('seg por lote',round((time.time()-t0)/10,2),'lotes',len(tri)//16,flush=True)
        if k and k%3200==0: print(' ..',k,round(tot/(k/16),3),flush=True)
        bb=[aug(i) for i in tri[k:k+16]]; x=torch.stack([q[0] for q in bb]); y=torch.stack([q[1] for q in bb])
        p=fwd(x).clamp(1e-5,1-1e-5)
        bce=Fn.binary_cross_entropy(p,y); inter=(p*y).sum((1,2,3)); dice=1-(2*inter+1)/(p.sum((1,2,3))+y.sum((1,2,3))+1)
        loss=bce+dice.mean(); opt.zero_grad(); loss.backward(); opt.step(); tot+=loss.item()
    print('ép',ep+1,'pérdida',round(tot/(len(tri)/16),3),'| roboflow prueba',iou(rft),'| manos nuevas',iou(tei),'| piel oscura',iou(tei,True),'| tus videos',iou(own),flush=True)
    net.eval(); torch.onnx.export(net,torch.zeros(5,3,128,128),'nail_seg_v5.onnx',input_names=['image'],output_names=['probabilities'],opset_version=13,dynamo=False,dynamic_axes={'image':{0:'n'},'probabilities':{0:'n'}})
print('listo')
