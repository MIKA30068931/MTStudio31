import json, numpy as np; from PIL import Image, ImageDraw, ImageFilter
N=2048; r=json.load(open('reperes.json')); c=json.load(open('calage.json')); k,mp,mq=c['k'],np.array(c['mp']),np.array(c['mq'])
ph=Image.open('photo.jpg').convert('RGB'); F=ph.width/1500; ph=np.asarray(ph).astype('f4')/255
old=Image.open('peau.png').convert('RGB')   # 1024, repère d'origine
at=old.resize((940,940),Image.LANCZOS); atlas=Image.new('RGB',(N,N),(235,210,196)); atlas.paste(at,(1100,0))
b=(.63,.175,.63+1100/2940,.175+2048/2940); im=old.transform((1100,2048),Image.EXTENT,(b[0]*1024,b[1]*1024,b[2]*1024,b[3]*1024),Image.BICUBIC); atlas.paste(im,(0,0)); A=np.asarray(atlas).astype('f4')/255
u=np.fromfile('uvs.bin','<f4').reshape(N,N,4)[:, :1100]; ok=u[...,3]>0
x=(u[...,0]*1024-mq[0])/k+mp[0]; y=(u[...,1]*1024-mq[1])/k+mp[1]   # pixels de la photo (base 1500)
def lire(I,x,y):
    H,W=I.shape[:2]; x=np.clip(x,0,W-1.01); y=np.clip(y,0,H-1.01); i=x.astype(int); j=y.astype(int); a=(x-i)[...,None]; b=(y-j)[...,None]
    if I.ndim==2: a,b=a[...,0],b[...,0]
    return (I[j,i]*(1-a)+I[j,i+1]*a)*(1-b)+(I[j+1,i]*(1-a)+I[j+1,i+1]*a)*b
P=lire(ph,x*F,y*F)
m=Image.new('L',(1500,2000)); ImageDraw.Draw(m).polygon([(755,452),(600,478),(520,560),(490,660),(452,740),(432,860),(425,950),(438,1080),(462,1200),(505,1300),(600,1398),(750,1452),(900,1398),(995,1300),(1040,1200),(1066,1080),(1076,950),(1066,860),(1050,740),(1020,660),(985,560),(910,478)],fill=255)
m=np.asarray(m.filter(ImageFilter.GaussianBlur(16))).astype('f4')/255
z=np.clip((u[...,2]-.1)/.3,0,1); w=lire(m,x,y)*z*z*(3-2*z)*ok*((x>0)&(x<1499)&(y>0)&(y<1999))
def flou(I,w,s):
    f=lambda a:np.asarray(Image.fromarray(a.astype('f4'),'F').filter(ImageFilter.GaussianBlur(s))) if False else gauss(a,s)
    q=f(w)+1e-4; return np.stack([f(I[...,i]*w)/q for i in range(3)],-1)
def gauss(a,s):
    r=int(s*2.5); g=np.exp(-.5*(np.arange(-r,r+1)/s)**2); g/=g.sum(); L=a.shape
    n0=L[0]+2*r; fa=lambda a:np.fft.irfft(np.fft.rfft(np.pad(a,((0,0),(r,r))),axis=1)*np.fft.rfft(np.r_[g,np.zeros(a.shape[1]+2*r-len(g))]),a.shape[1]+2*r,axis=1)[:,2*r:]
    return fa(fa(a).T).T
O=A[:,:1100]; W=(w>.5).astype('f4'); lo,lp=flou(O,W,70),flou(P,W,70)
mo,mp2=O[W>0].mean(0),P[W>0].mean(0); print('moyennes',mo,mp2)
teint=mp2*1.45*np.array([.97,.99,1.04])   # le teint de la photo, ramené à la clarté d'une peau éclairée
A=np.clip(A*(teint/mo)**1.0,0,1); O=A[:,:1100]   # cou, mains et oreilles prennent le même teint
v=w>0; lo=np.where(v[...,None],lo,mo); lp=np.where(v[...,None],np.maximum(lp,.03),mp2)
Q=teint*(lo/mo)**.35*(lp/mp2)**.55*(np.maximum(P,.004)/lp)
Q=np.where(Q>.8,.8+(1-np.exp(-(Q-.8)/.2))*.2,Q); w=np.where(v,w,0); Q=np.where(v[...,None],Q,O)
A[:,:1100]=O*(1-w[...,None])+Q*w[...,None]
Image.fromarray((A*255+.5).astype('u1')).save('atlas.png'); Image.fromarray((A*255+.5).astype('u1')).save('atlas.webp',quality=86,method=6)
Image.fromarray((A[450:1650,250:1100]*255).astype('u1')).save('coin.png')

# ---------- autres matières prises dans la photo
f=F; crop=lambda a,b,c,d:np.asarray(Image.open('photo.jpg').convert('RGB').crop((int(a*f),int(b*f),int(c*f),int(d*f)))).astype('f4')/255
def tuile(T,force,cote):  # éclairage retiré, puis miroir dans les deux sens : aucun raccord visible
    lf=np.stack([gauss(np.pad(T[...,i],40,mode='edge'),16)[40:-40,40:-40] for i in range(3)],-1); T=T.mean((0,1))*np.clip(T/np.maximum(lf,.01),0,4)**force
    T=np.concatenate([T,T[:,::-1]],1); T=np.concatenate([T,T[::-1]],0); return np.asarray(Image.fromarray((np.clip(T,0,1)*255).astype('u1')).resize(cote,Image.LANCZOS)).astype('f4')/255
sauve=lambda a,n,q=84:Image.fromarray((np.clip(a,0,1)*255+.5).astype('u1')).save(n,quality=q,method=6)
B=tuile(crop(668,1738,806,1992),.9,(384,704)); sauve(B*1.05,'brocart.webp')
L=tuile(crop(190,1600,330,1665),.9,(320,160)); print('laine',L.mean((0,1))); sauve(L/L.mean()*np.array([.115,.11,.135]),'laine.webp')
h=Image.open('t_Hair.png').convert('RGBA').resize((1024,1024)); h=np.asarray(h).astype('f4')/255
M=tuile(crop(1150,880,1300,1340),.95,(300,1024)); M=M.mean(-1,keepdims=True)*.7+M*.3; M=M/M.mean()*np.array([.052,.05,.056]); M=np.tile(M,(1,4,1))[:1024,:1024]
sauve(np.concatenate([np.clip(M,.0,.6)*(.55+.45*h[...,:3]),h[...,3:]],-1),'cheveux.webp',82)
e=np.asarray(Image.open('t_Eyes.png').convert('RGB')).astype('f4')/255; r=(e[...,0]>e[...,1]*1.8)[...,None]; g0=np.stack([gauss(r[...,0].astype('f4'),5)]*3,-1)
yy,xx=np.mgrid[0:1024,0:1024]; bord=np.zeros((1024,1024))
for cx,cy in((301,718),(722,303)): d=np.hypot(xx-cx,yy-cy)/118; bord=np.maximum(bord,np.exp(-((d-.97)/.12)**2))
iris=e*np.array([.62,.5,.5]); blanc=e*np.array([.62,.55,.53]); sauve((iris*g0+blanc*(1-g0))*(1-.7*bord[...,None]),'yeux.webp',88)
