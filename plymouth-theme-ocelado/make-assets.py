import cv2,numpy as np,subprocess,heapq,sys
from skimage.morphology import skeletonize
a=cv2.imread('l.png',-1); al=a[...,3]/255.; rgb=a[...,:3].astype(np.float32)
N=1600
EYE=(893,488);EA,EB=78,58
hard=al>.5
line=hard&(rgb.max(2)<45)
blue=hard&((rgb[...,0]-rgb[...,1])>60)
# full-logo png has the darker facets
f=cv2.imread('web/ocelado-logo.png',-1)
# thin strokes: skeleton, minus the filled eye/throat specks
sk=skeletonize(line)
n,l,s,_=cv2.connectedComponentsWithStats(sk.astype('uint8'),connectivity=8)
for i in range(1,n):
    if s[i,4]<40: sk[l==i]=0
# clean circles around the spots and a real pupil instead of skeleton scribbles
yy0,xx0=np.mgrid[0:N,0:N]
c=np.zeros((N,N),np.uint8)
for x,y,r in ((408,1047,84),(618,867,84),(806,842,62)):
    sk&=~(np.hypot(xx0-x,yy0-y)<r+5)
    cv2.circle(c,(x,y),r,1,1)
sk|=c>0
EX,EY=EYE
u=((xx0-EX)*np.cos(.12)+(yy0-EY)*np.sin(.12))/EA; v=(-(xx0-EX)*np.sin(.12)+(yy0-EY)*np.cos(.12))/EB
sk&=~(u*u+v*v<1)
# drop short dead ends (not the nostril)
sk=skeletonize(sk)
for _ in range(3):
    P=sk.astype(np.uint8); nbh=cv2.filter2D(P,-1,np.ones((3,3),np.uint8),borderType=cv2.BORDER_CONSTANT)-P
    for y,x in np.argwhere(sk&(nbh==1)):
        if x>1420 and y<620: continue
        path=[(y,x)]; seen={(y,x)}
        while len(path)<75:
            y0,x0=path[-1]
            nx=[(y0+b,x0+q) for b in(-1,0,1) for q in(-1,0,1) if (b or q) and sk[y0+b,x0+q] and (y0+b,x0+q) not in seen]
            if len(nx)!=1: break
            path.append(nx[0]); seen.add(nx[0])
        else: continue
        if len(nx)>1:
            for q in path[:-1]: sk[q]=0
sk[(np.hypot(xx0-335,yy0-986)<22)&(np.hypot(xx0-408,yy0-1047)>86)]=0
# geodesic order from the bottom of the neck
ys,xs=np.where(sk); D=np.full(sk.shape,np.inf,np.float32)
start=np.argmin((xs-0)**2*0.3+(ys-900)**2); 
pq=[(0.,ys[start],xs[start])]; D[ys[start],xs[start]]=0
while True:
    while pq:
        d,y,x=heapq.heappop(pq)
        if d>D[y,x]: continue
        for dy in(-1,0,1):
            for dx in(-1,0,1):
                Y,X=y+dy,x+dx
                if (dy or dx) and 0<=Y<N and 0<=X<N and sk[Y,X]:
                    e=d+(dy*dy+dx*dx)**.5
                    if e<D[Y,X]: D[Y,X]=e; heapq.heappush(pq,(e,Y,X))
    left=sk&np.isinf(D)
    if not left.any(): break
    # islands (eye, spots) start when the drawing passes near them
    ly,lx=np.where(left); done=np.argwhere(np.isfinite(D)); i=0
    dd=((done-np.array([ly[0],lx[0]]))**2).sum(1); j=dd.argmin()
    d0=D[tuple(done[j])]+dd[j]**.5; D[ly[0],lx[0]]=d0; pq=[(d0,ly[0],lx[0])]
D[np.isinf(D)]=0; mx=D[sk].max(); print('len',mx,sk.sum())
# every pixel near a stroke takes the order of its nearest stroke pixel
dist,lab=cv2.distanceTransformWithLabels((~sk).astype('uint8'),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)
val=np.zeros(lab.max()+1,np.float32); val[lab[sk]]=D[sk]; order=val[lab]/mx
import os
K=float(os.environ['K']); W,H=int(1920*K),int(1080*K)
def comp(size):
    k=size/N; w=float(1.15*max(K,.9)/k)  # half stroke in source px
    cov=np.clip((w-dist)+.5/k*.5,0,1/k)*k
    rs=lambda m:cv2.resize(m.astype(np.float32),(size,size),interpolation=cv2.INTER_AREA)
    return rs(np.clip(cov*1.3,0,1)),rs(order),rs
size=round(430*K); X0=(W-size)//2; Y0=0
st,od,rs=comp(size)
# spots: centres from the blue mask
nb,lb,sb,cb=cv2.connectedComponentsWithStats(cv2.morphologyEx(blue.astype('uint8'),cv2.MORPH_ERODE,np.ones((5,5))))
sp=sorted([(cb[i][0],cb[i][1],sb[i,2]/2+3) for i in range(1,nb) if sb[i,4]>900],key=lambda t:-t[2]); print(sp)
sp=[sp for sp in sorted({(round(x),round(y),round(r)) for x,y,r in sp})]; print(sp)
inner=np.abs(rgb-np.array([148,48,20])).sum(2)<70
fill=(hard&~line&~blue)
yy,xx=np.mgrid[0:size,0:size].astype(np.float32)
logo=cv2.resize(rgb*al[...,None],(size,size),interpolation=cv2.INTER_AREA)
walls=cv2.dilate(sk.astype(np.uint8),np.ones((5,5),np.uint8))
ff=walls.copy(); m0=np.zeros((N+2,N+2),np.uint8); cv2.floodFill(ff,m0,EYE,2); eyem=ff==2; print('eye area',eyem.sum())
PX,PY=EYE[0]+4,EYE[1]+4
slit=(np.abs(xx0-PX)/15.)**1.5+(np.abs(yy0-PY)/56.)**1.5<1
rad=np.hypot((xx0-PX)/1.15,yy0-PY)
eye=rs(eyem); pup=rs(slit&eyem); hot=rs(np.exp(-(rad/62.)**2)*eyem)
halo_e=rs(cv2.GaussianBlur(eyem.astype(np.float32),(0,0),60)); 
S=lambda t,a,b:(lambda u:u*u*(3-2*u))(min(max((t-a)/(b-a),0),1))
ON=6.0
from PIL import Image,ImageDraw,ImageFont
Q=4
def text(t,px0,wg=400,sp=0):
    px=round(px0*K); F=ImageFont.truetype('/usr/share/fonts/truetype/google-fonts/ofl/sourcesans3/SourceSans3[wght].ttf',px*Q); F.set_variation_by_axes([wg])
    w=int(F.getlength(t))+8*Q+sp*Q*len(t); w+=(-w)%(2*Q); h=(px*2)*Q; I=Image.new('L',(w,h)); d=ImageDraw.Draw(I); x=4*Q
    for ch in t:
        d.text((x,int(px*1.4)*Q),ch,255,F,anchor='ls'); x+=F.getlength(ch)+sp*Q
    return np.asarray(I.resize((w//Q,h//Q),Image.LANCZOS),np.float32)/255
def spinner(t,R,th):
    n=int(R+8); y,x=np.mgrid[-n:n+1,-n:n+1].astype(np.float32); d=np.hypot(x,y)
    band=np.clip(th/2+.5-np.abs(d-R),0,1)
    full=S(t,ON,ON+.5); head=(t*1.0%1)*2*np.pi; a=(head-np.arctan2(x,-y))%(2*np.pi)
    span=2*np.pi*(.30+(.70)*full); arc=np.clip((span-a)*R+.5,0,1)*(np.clip(1-a/span,0,1)**.6*(1-full)+full)
    return band,np.maximum(band*arc,band*full)
def put(out,m,cx,cy,col,g):
    h,w=m.shape; y=int(cy-h//2); x=int(cx-w//2)
    out[y:y+h,x:x+w]=np.clip(out[y:y+h,x:x+w]+m[...,None]*np.array(col,np.float32)*g,0,255)
INK=(222,232,226); GRN=(147,191,63)
N1=text('Ocelado',46,400,1); P1=text('Powered by openSUSE',25,400,0)
N2=text('Ocelado',34); P2=text('Powered by openSUSE',34)
LAYOUT='V'; ASSET=1; SPOT=None
def frame(t,mode,T):
    img=np.zeros((size,size,3),np.float32)
    p=S(t,.2,1.9)*1.08
    draw=np.clip((p-od)*14,0,1) if p>0 else 0
    ink=np.array([196,214,203],np.float32) # soft mint white (BGR)
    if mode=='B':
        g=S(t,1.5,2.7)
        img+=facets*g
    img=img*(1-(st*draw)[...,None])+ink*(st*draw)[...,None]*(0.92 if mode=='A' else .75)
    ge=S(t,1.5,2.7); E0=np.array([40,52,8],np.float32)
    img=img*(1-eye[...,None]*ge)+eye[...,None]*ge*E0
    L=S(t,ON,ON+.55)*(1+.35*np.exp(-((t-ON-.5)/.22)**2))/1.0
    if L>0:
        lit=np.array([120,190,40],np.float32)*eye[...,None]*.75+np.array([190,250,150],np.float32)*hot[...,None]*.75
        img=img*(1-eye[...,None]*min(L,1))+lit*L
        img+=halo_e[...,None]*np.array([140,205,60],np.float32)*L*.6*(1-eye[...,None])
    img*=(1-pup[...,None]*ge)
    for i,(x,y,r) in enumerate(ORDER):
        k=size/N; cx,cy,rr=x*k,y*k,r*k
        on=S(t,1.7+i*.28,2.2+i*.28)
        if on<=0: continue
        ph=(t-2.9-i*.28)/2.2
        pulse=1 if SPOT is None else SPOT
        d=np.hypot(xx-cx,yy-cy)
        disc=np.clip(rr*.80-d+.5,0,1); core=np.clip(rr*.42-d+.5,0,1); halo=np.exp(-np.maximum(d-rr*.8,0)/(rr*.55))*(1-disc)*.28
        v=on*pulse
        img=img*(1-disc[...,None])+disc[...,None]*np.array([214,96,44],np.float32)*v
        img=img*(1-core[...,None]*.85)+core[...,None]*.85*np.array([255,178,124],np.float32)*v
        img+=halo[...,None]*np.array([214,96,44],np.float32)*v
    o=S(t,T-.5,T-.1)
    out=np.zeros((H,W,3),np.uint8); out[Y0:Y0+size,X0:X0+size]=np.clip(img*(1-o),0,255)
    if ASSET: return out
    k=1-o; ga=S(t,2.2,3.0)*k; gb=S(t,2.6,3.4)*k; gc=S(t,2.8,3.6)*k; lit=S(t,ON,ON+.5)
    if LAYOUT=='V':
        put(out,N1,W/2,Y0+size+14,INK,.92*ga)
        b,a=spinner(t,19,2.6); put(out,b,W/2,Y0+size+112,INK,.13*gb); put(out,a,W/2,Y0+size+112,GRN,gb)
        put(out,P1,W/2,H-92,INK,.60*gc)
    else:
        y=Y0+size+38; gap=30; Rr=13; tw=N2.shape[1]+P2.shape[1]+2*gap+2*Rr; x0=(W-tw)/2
        put(out,N2,x0+N2.shape[1]/2,y,INK,.92*ga); cx=x0+N2.shape[1]+gap+Rr
        b,a=spinner(t,Rr,2.4); put(out,b,cx,y+5,INK,.13*gb); put(out,a,cx,y+5,GRN,gb)
        put(out,P2,cx+Rr+gap+P2.shape[1]/2,y,INK,.80*gc)
    return out
facets=cv2.resize(rgb*fill[...,None],(size,size),interpolation=cv2.INTER_AREA)*.62
ORDER=sorted(sp,key=lambda q:-q[1])[:1]+sorted(sorted(sp,key=lambda q:-q[1])[1:],key=lambda q:q[0])

D=os.environ['OUT']; os.makedirs(D,exist_ok=True); g=globals()
x0,y0,x1,y1=[round(v*K) for v in (8,34,412,396)]
fr=lambda t:frame(t,'B',99)[Y0:Y0+size,X0:X0+size][y0:y1,x0:x1]
sv=lambda n,i:cv2.imwrite(f'{D}/{n}.png',i,[cv2.IMWRITE_PNG_COMPRESSION,9])
NF=52
for i in range(NF): sv(f'intro-{i}',fr(.2+i/20))
SPOT=.82; base=fr(5.); sv('head',base); SPOT=1.; bright=fr(5.); info=[]
for n,(x,y,rr) in enumerate(ORDER):
    k=size/N; c=int(rr*k*1.75); cx,cy=round(x*k)-x0,round(y*k)-y0
    X,Y=max(cx-c,0),max(cy-c,0); m=bright.copy()
    # only this spot bright
    sv(f'spot-{n}',bright[Y:cy+c,X:cx+c]); info+= [X,Y]
SPOT=.82; lit=fr(8.); d=np.abs(lit.astype(int)-base).max(2); ys,xs=np.where(d>1); a,b=xs.min(),ys.min(); print('eye',a,b,xs.max(),ys.max())
sv('eye',lit[b:ys.max()+1,a:xs.max()+1]); info+=[a,b]
def rgba(n,m,col):
    o=np.zeros(m.shape+(4,),np.uint8); o[...,:3]=col; o[...,3]=np.clip(m*255,0,255); sv(n,o)
rgba('name',text('Ocelado',46,400,1),INK); rgba('powered',text('Powered by openSUSE',25),INK)
rgba('name-line',text('Ocelado',34),INK); rgba('powered-line',text('Powered by openSUSE',34),INK)
ON=1e9
def spin(pre,R,th,nn):
    for i in range(nn):
        b,a=spinner(i/nn,R*K,th*K); al=np.clip(.13*b+a,0,1); o=np.zeros(b.shape+(4,),np.uint8)
        w=np.divide(a,al,out=np.zeros_like(a),where=al>0)[...,None]; o[...,:3]=np.array(GRN)*w+np.array(INK)*(1-w); o[...,3]=al*255; sv(f'{pre}-{i}',o)
    b,_=spinner(0,R*K,th*K); rgba(pre+'-full',b,GRN)
spin('spin',19,2.6,40); spin('spin-line',13,2.4,40)
# password field and bullet
def rr(w,h,rad,lw):
    y,x=np.mgrid[0:h,0:w].astype(np.float32); qx=np.abs(x-(w-1)/2)-(w/2-rad-1); qy=np.abs(y-(h-1)/2)-(h/2-rad-1)
    d=np.hypot(np.maximum(qx,0),np.maximum(qy,0))+np.minimum(np.maximum(qx,qy),0)-rad
    return np.clip(.5-d,0,1),np.clip(lw/2+.5-np.abs(d+lw/2),0,1)
f_,e=rr(round(340*K),round(50*K),12*K,1.6*K); al=np.maximum(f_*.92,e); o=np.zeros(f_.shape+(4,),np.uint8); o[...,:3]=np.array((18,22,10))*(1-e[...,None])+np.array(GRN)*e[...,None]; o[...,3]=al*255; sv('entry',o)
n=round(11*K); y,x=np.mgrid[0:n,0:n]-(n-1)/2; rgba('bullet',np.clip(n/2-.5-np.hypot(x,y)+.5,0,1),INK)
print('info',info,'head',x1-x0,y1-y0,'off',X0+x0-W/2)
open(f'{D}/geometry','w').write(' '.join(map(str,info)))
