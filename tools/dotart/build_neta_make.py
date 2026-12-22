# -*- coding: utf-8 -*-
"""ネタ作り(ガチャ)の演出の絵 images/gacha/neta_make.webp を作る。生成AIは使わない(形はすべて原画から取る)。
  原画: images/parts/neta_make_source.gif(ユーザーが用意した 360×640・30コマ。2026-12-22)
  python3 tools/dotart/build_neta_make.py           … 作り直して、いまの絵と1ドットずつ比べる(書きかえない)
  python3 tools/dotart/build_neta_make.py --write   … images/gacha/neta_make.webp に書き出す
できあがり: 216×384 の30コマを6列に並べたもの(口なし)。31枚目は、12〜30コマ目でいちばん暗い点だけを集めた「光の無い部屋」(威力9の虹色の光の土台。js/gacha.js が使う)。

1) コマ方向のノイズ取り(動かない所は全コマで同じ色にする)
2) 主人公の肌・髪・ほお・スーツ・ネクタイ・シャツを、ゲームのドット絵(images/px2/hero_*)の色へ寄せる。口はまわりの肌の色で埋める(ART_RULES: 鼻口は描かない)
3) 細い線(輪郭・文字・机のふち)を先に見つけて、線が切れないように置く。残りは 5x5 の多数決で1ドットの色を決める
   色は「部屋」「主人公と机」「電球」「肌」で別々に決める(壁に肌の色がにじむ、などを防ぐ)。原画が変わらないドットは前のコマのまま
4) 光の場面(15コマ目〜)は、止まった絵の上に、原画から測った光を段階で重ねる(下の絵がにごらない)"""
import io, os, sys, time
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..')
SRC_GIF,OUT=os.path.join(ROOT,'images/parts/neta_make_source.gif'),os.path.join(ROOT,'images/gacha/neta_make.webp')
def frames():
    g=Image.open(SRC_GIF); F=[]
    for i in range(g.n_frames): g.seek(i); F.append(np.asarray(g.convert('RGB')))
    return np.stack(F).astype(np.float32)

# ---- 色(人の目に合わせた色の空間 OKLab)と、色をまとめる・縮める部品
def lin(c): c=c/255.; return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def unlin(c): c=np.clip(c,0,1); return np.where(c<=.0031308,c*12.92,1.055*c**(1/2.4)-.055)*255
M1=np.array([[.4122214708,.5363325363,.0514459929],[.2119034982,.6806995451,.1073969566],[.0883024619,.2817188376,.6299787005]],np.float32)
M2=np.array([[.2104542553,.7936177850,-.0040720468],[1.9779984951,-2.4285922050,.4505937099],[.0259040371,.7827717662,-.8086757660]],np.float32)
def oklab(rgb): return np.cbrt(lin(rgb.astype(np.float32))@M1.T)@M2.T.astype(np.float32)
def okrgb(lab): return unlin(((lab@np.linalg.inv(M2).T)**3)@np.linalg.inv(M1).T)
def kmeans(X,w,k,it=40,seed=0):
    rng=np.random.default_rng(seed); C=X[[rng.choice(len(X),p=w/w.sum())]]
    d=((X-C[0])**2).sum(1)
    for _ in range(k-1):
        p=d*w; i=rng.choice(len(X),p=p/p.sum()); C=np.vstack([C,X[i]]); d=np.minimum(d,((X-X[i])**2).sum(1))
    for _ in range(it):
        a=np.concatenate([((x[:,None]-C[None])**2).sum(-1).argmin(1) for x in np.array_split(X,max(1,len(X)//20000))])
        for j in range(k):
            m=a==j
            if m.any(): C[j]=(X[m]*w[m,None]).sum(0)/w[m].sum()
    return C
def rs(im,size,f=Image.LANCZOS): return np.stack([np.asarray(Image.fromarray(im[...,c],'F').resize(size,f)) for c in range(3)],-1)

# ---- コマ方向のノイズ取り(動かない所は同じ色に)・塗り広げ
def potts(X,LAM):
    n_t=X.shape[0]; sh=X.shape; X=X.reshape(n_t,-1,3).astype(np.float64)
    c1=np.concatenate([np.zeros((1,)+X.shape[1:]),np.cumsum(X,0)]); c2=np.concatenate([np.zeros((1,X.shape[1])),np.cumsum((X**2).sum(-1),0)])
    N=X.shape[1]; best=np.full((n_t+1,N),np.inf); best[0]=-LAM; prev=np.zeros((n_t+1,N),np.int16)
    for t in range(1,n_t+1):
        for s in range(t):
            v=best[s]+LAM+(c2[t]-c2[s])-((c1[t]-c1[s])**2).sum(-1)/(t-s); m=v<best[t]; best[t][m]=v[m]; prev[t][m]=s
    out=np.zeros(X.shape,np.float32); t=np.full(N,n_t)
    while (t>0).any():
        i=np.where(t>0)[0]; e=t[i]; s=prev[e,i].astype(int); mean=((c1[e,i]-c1[s,i])/(e-s)[:,None]).astype(np.float32)
        for k in range(n_t):
            m=(s<=k)&(k<e); out[k,i[m]]=mean[m]
        t[i]=s
    return out.reshape(sh)
def grow(seed,ok,it=400):
    r=seed&ok
    for _ in range(it):
        q=r.copy(); q[1:]|=r[:-1]; q[:-1]|=r[1:]; q[:,1:]|=r[:,:-1]; q[:,:-1]|=r[:,1:]; q&=ok
        if (q==r).all(): break
        r=q
    return r

W,H,T=216,384,30; LIT0=14; LAST=20; AB=1.5      # AB: 色味のちがいを明るさより重く見る
GAME={'K':(26,18,22),'hair':(46,44,50),'hairHi':(112,112,120),'skin':(250,204,170),'skinSh':(238,160,125),'cheek':(246,150,140),'suit':(236,22,28),'suitSh':(176,10,18),'tie':(250,212,44),'tieSh':(206,150,24),'white':(250,250,250),'whiteSh':(196,204,232)}
G_=lambda k: oklab(np.array(GAME[k],np.float32))
SRC={'suit':(200,40,36),'suitSh':(140,24,24),'tie':(232,182,48),'tieSh':(196,136,38)}; SIG={'suit':.07,'suitSh':.05,'tie':.06,'tieSh':.05}
yy,xx=np.mgrid[0:640,0:360]
def poly(*ps):
    m=Image.new('L',(360,640)); d=ImageDraw.Draw(m)
    for p in ps: d.polygon(p,fill=1)
    return np.asarray(m)>0
POSE=lambda t: 'A' if t<=8 else 'B'          # A=悩む(0〜8) B=ひらめく(9〜)
HAIR={'A':poly([(96,318),(112,284),(122,270),(140,254),(150,247),(178,247),(214,254),(250,268),(262,290),(270,318),(266,342),(252,352),(240,350),(230,339),(200,336),(180,327),(151,324),(143,334),(134,345),(129,366),(116,360),(107,345),(105,322)]),
      'B':poly([(66,303),(68,320),(79,322),(83,336),(87,350),(98,358),(113,366),(117,330),(123,307),(140,301),(165,305),(178,305),(190,302),(203,307),(208,322),(212,340),(228,338),(234,293),(216,248),(189,237),(126,235),(106,243),(92,260),(74,278)])}
SEED={'A':[(330,165),(385,190),(405,185),(350,250),(370,245),(355,104),(376,112),(470,135),(476,140)],'B':[(300,130),(380,130),(330,150),(362,84),(376,98),(395,120),(470,120),(476,122)]}   # 顔・耳・手 (y,x)
HANDB=poly([(257,421),(262,411),(269,404),(272,398),(276,395),(279,398),(278,407),(284,410),(288,406),(292,402),(298,400),(302,404),(302,414),(297,420),(290,426),(282,430),(270,432),(262,433),(258,428)])
HANDA=poly([(220,352),(228,344),(238,344),(250,348),(254,358),(254,376),(249,392),(247,405),(225,403),(226,386),(228,374),(221,362)])
HAND8=poly([(234,368),(241,361),(250,357),(258,358),(267,370),(267,386),(259,400),(258,410),(238,410),(237,394),(232,380)])
CHEEK={'A':[(145,384,15,11),(210,402,10,9)],'B':[(136,366,12,7),(200,366,10,7)]}                 # ほお(x,y,横,縦)
SHIRT={'A':poly([(140,404),(182,420),(180,440),(166,462),(153,456),(144,432)],[(112,476),(118,456),(134,456),(126,470),(124,484),(114,484)],[(222,398),(250,400),(249,412),(224,410)]),
       'B':poly([(131,396),(172,402),(172,440),(160,460),(150,442),(138,420)],[(109,480),(110,462),(118,454),(126,454),(118,464),(117,480)])}
FG={'A':poly([(55,462),(80,400),(98,345),(94,300),(120,262),(145,240),(215,244),(270,275),(274,345),(258,372),(262,420),(300,452),(335,500),(330,592),(150,628),(40,592),(34,490)]),
    'B':poly([(55,462),(78,402),(74,335),(62,302),(90,255),(125,232),(200,234),(236,270),(238,345),(232,400),(262,398),(290,376),(312,390),(312,436),(300,444),(305,456),(335,500),(330,592),(150,628),(40,592),(34,490)])}
BURST=((xx-178)**2+(yy-118)**2<152**2)&(yy<236)
dot=lambda m,th=.5: np.asarray(Image.fromarray(m.astype(np.float32),'F').resize((W,H),Image.BOX))>th
FGD={k:dot(v) for k,v in FG.items()}; BUD=dot(BURST)
MOUTH=np.zeros((640,360),bool); MOUTH[356:424,138:210]=True; MOD=dot(MOUTH,.01)

def bilat(im,r,ss,sr):
    p=np.pad(im,((r,r),(r,r),(0,0)),'edge'); num=np.zeros_like(im); den=np.zeros(im.shape[:2]+(1,),np.float32)
    for dy in range(-r,r+1):
        for dx in range(-r,r+1):
            if dy*dy+dx*dx>r*r+1: continue
            q=p[r+dy:r+dy+im.shape[0],r+dx:r+dx+im.shape[1]]; w=np.exp(-(dy*dy+dx*dx)/(2*ss*ss)-((q-im)**2).sum(-1,keepdims=True)/(2*sr*sr)); num+=q*w; den+=w
    return num/den
SK=oklab(np.array((239,211,175),np.float32)); CK=oklab(np.array((238,170,140),np.float32)); SS=oklab(np.array((214,150,122),np.float32))
def skinmask(lab,t):
    d=np.sqrt(((lab-SK)**2).sum(-1)); ok=(d<.17)&(lab[...,0]>.55)&(np.hypot(lab[...,1],lab[...,2])>.032); s=np.zeros(ok.shape,bool)
    for y,x in SEED[POSE(t)]: s[y-2:y+3,x-2:x+3]=True
    ok[:236]=False; ok[520:]=False; ok[:,:60]=False; ok[:,348:]=False; hand=ok&HANDB
    if t<=8: hand=ok&(HANDA if t<8 else HAND8); ok[:,(227 if t<8 else 231):]=False
    else: ok[:,222:]=False
    return grow(s,ok)|hand
def recolor(im,t):
    lab=oklab(im); m=skinmask(lab,t); num=np.zeros_like(lab); den=np.zeros(lab.shape[:2]+(1,),np.float32); Y,X=yy[...,None],xx[...,None]
    for k,sg in SIG.items():
        s=oklab(np.array(SRC[k],np.float32)); w=np.exp(-((lab-s)**2).sum(-1,keepdims=True)/(2*sg*sg)); w=w*((Y>300) if k[:4]=='suit' else ((Y>400)&(Y<475)&(X>125)&(X<185))); num+=w*(G_(k)-s); den+=w
    o=lab+num/np.maximum(den,1.)
    # 肌: 明るさの落ち方で「肌→影」、ほおの中だけは赤みで「肌→ほお」。どちらも濃いほど濃くなる一本道にして、輪っか状のムラを出さない
    v=np.clip((SK[0]-lab[...,0])/(SK[0]-SS[0]),0,1.5)[...,None]; u=np.clip((lab[...,1]-SK[1])/(CK[1]-SK[1]),0,1)[...,None]; ck=np.zeros(m.shape,bool)
    for x,y,a,b in CHEEK[POSE(t)]: ck|=((xx-x)/a)**2+((yy-y)/b)**2<1.6
    ck=ck[...,None]; sk=G_('skin')+np.where(ck,u*(G_('cheek')-G_('skin')),np.where(v>.30,v,0)*(G_('skinSh')-G_('skin'))); o=np.where(m[...,None],sk,o); out=okrgb(o).astype(np.float32); c=np.hypot(lab[...,1],lab[...,2]); L=lab[...,0]
    h=HAIR[POSE(t)]&(L<.60)&(c<.035)&~m; out[h&(L<.215)]=GAME['K']; out[h&(L>=.215)&(L<.385)]=GAME['hair']; out[h&(L>=.385)&(L<.56)]=GAME['hairHi']      # 髪は3色だけ
    w=SHIRT[POSE(t)]&(c<.03)&(L>.60)&~m; out[w&(L>=.86)]=GAME['white']; out[w&(L<.86)]=GAME['whiteSh']                                                    # シャツは白と影の2色
    return out,m
def erase_mouth(im,t):
    """口の所だけを、まわりの肌の色でなだらかに埋める"""
    if t==0: return im
    if t>=9:
        ox,oy={9:(-2,-1),10:(-4,-6),11:(-1,-1)}.get(t,(0,0)); m=poly([(x+ox,y+oy) for x,y in [(149,367),(187,367),(187,380),(184,388),(180,394),(173,398),(160,398),(154,394),(150,386),(148,377)]]); y0,y1,x0,x1=355,408,135,200; b=im[y0:y1,x0:x1].copy(); k=m[y0:y1,x0:x1]
        b[k]=np.median(b[~k&(oklab(b)[...,0]>.8)],0)
        for _ in range(600):
            n=(np.roll(b,1,0)+np.roll(b,-1,0)+np.roll(b,1,1)+np.roll(b,-1,1))/4; b[k]=n[k]
        out=im.copy(); out[y0:y1,x0:x1]=b; return out
    y0,y1,x0,x1=384,420,146,198; box=im[y0:y1,x0:x1].copy(); lab=oklab(box); f=lab.reshape(-1,3); base=np.median(f[f[:,0]>.8],0)
    d=np.sqrt(((lab-base)**2).sum(-1)); m=d>.035; s=np.zeros(m.shape,bool)
    s[8:-8,16:-12]=True
    m=grow(s,m)
    for _ in range(2):
        q=m.copy(); q[1:]|=m[:-1]; q[:-1]|=m[1:]; q[:,1:]|=m[:,:-1]; q[:,:-1]|=m[:,1:]; m=q
    m[0]=m[-1]=False; m[:,0]=m[:,-1]=False; box[m]=np.median(box[~m&(d<.035)],0)
    for _ in range(500):
        n=(np.roll(box,1,0)+np.roll(box,-1,0)+np.roll(box,1,1)+np.roll(box,-1,1))/4; box[m]=n[m]
    out=im.copy(); out[y0:y1,x0:x1]=box; return out
def morph(L,r,f):
    p=np.pad(L,r,'edge'); o=None
    for dy in range(-r,r+1):
        for dx in range(-r,r+1):
            if dy*dy+dx*dx>r*r+1: continue
            q=p[r+dy:r+dy+L.shape[0],r+dx:r+dx+L.shape[1]]; o=q if o is None else f(o,q)
    return o
def lines(im,face):
    """細い線を見つける。1=まわりより暗い細い線 2=まわりより明るい細い線"""
    L=oklab(im)[...,0]; dk=morph(morph(L,2,np.maximum),2,np.minimum)-L; lt=L-morph(morph(L,2,np.minimum),2,np.maximum); o=np.zeros(L.shape,np.uint8); o[lt>.10]=2; o[(dk>.075)&(dk>=lt)]=1; o[face&(dk<.2)]=0; return o
def glass(t):
    x,y,r,b=(178,130,30,192) if t<=10 else (177,116,45,220) if t==11 else (178,122,39,213); return (((xx-x)**2+(yy-y)**2<(r+7)**2)|((abs(xx-x)<24)&(yy>=y)&(yy<b+5)))
FACE={'A':poly([(128,316),(226,316),(226,420),(128,420)],[(116,455),(166,455),(166,492),(116,492)]),'B':poly([(108,296),(212,296),(212,402),(108,402)],[(113,452),(166,452),(166,484),(113,484)])}
def prep(a):
    im,t=a; s=bilat(im,2,1.4,22.); s=np.where(FG[POSE(t)][...,None],s,bilat(s,3,2.0,13.))
    if t>=9: b=bilat(bilat(im,3,2.0,18.),3,2.0,12.); g=glass(t); q=b[:244,16:344]; q=bilat(bilat(q,4,3.,26.),4,3.,18.); b2=b.copy(); b2[:240,20:340]=q[:240,4:324]; s=np.where(BURST[...,None],np.where(g[...,None],b,b2),s)
    r,m=recolor(s,t); r=np.clip(r,0,255); 
    ln=lines(r,FACE[POSE(t)]); keep=~(BURST&~glass(t)) if t>=9 else True; ln=np.where(keep,ln,0)
    if t: r2,m2=recolor(erase_mouth(s,t),t); r2=np.clip(r2,0,255)
    else: r2,m2=r,m
    return r,m,ln.astype(np.uint8),r2,m2,np.where(keep,lines(r2,FACE[POSE(t)]),0).astype(np.uint8)
M=np.array([1,AB,AB],np.float32)
def near(lab,C): return (((lab[...,None,:]-C)*M)**2).sum(-1).argmin(-1)
def vote(a):
    """1ドット=原画の1.67px。3倍に広げた 5x5=25点 から色を決める。
    線の点が4割以上あるドットは線の色(線の中だけの多数決)、線が細くて2ドットに分かれた所は濃い方の1ドットに置く。ほかは線を除いた多数決"""
    im,skm,ln,pals,reg,upd=a; idx=np.flatnonzero(upd); out=np.zeros(H*W,int)
    if not len(idx): return out.reshape(H,W)
    big=lambda z,f: np.asarray(z.resize((1080,1920),f)).reshape(H,5,W,5,-1).transpose(0,2,1,3,4).reshape(H*W,25,-1)
    u=np.clip(rs(im,(1080,1920),Image.BICUBIC),0,255).reshape(H,5,W,5,3).transpose(0,2,1,3,4).reshape(H*W,25,3); l=big(Image.fromarray(ln),0)[...,0]; d1=(l==1).mean(1).reshape(H,W); d2=(l==2).mean(1).reshape(H,W)
    def ridge(f):
        q=np.pad(f,1); c=f; return ((c>=.40)|((c>=.24)&(((c>=q[1:-1,:-2])&(c>q[1:-1,2:])&(q[1:-1,:-2]+c+q[1:-1,2:]<1.3))|((c>=q[:-2,1:-1])&(c>q[2:,1:-1])&(q[:-2,1:-1]+c+q[2:,1:-1]<1.3)))))
    use1=ridge(d1).ravel(); use2=(ridge(d2)&(d2>d1)).ravel()&~use1; sk=np.asarray(Image.fromarray(skm.astype(np.float32),'F').resize((W,H),Image.BOX)).ravel()>.6
    av=oklab(np.clip(rs(im,(W,H)),0,255)).reshape(-1,3); lab=oklab(u); offs=np.cumsum([0]+[len(p) for p in pals]); allC=np.vstack(pals); r=reg.ravel()
    for k,allow in ((0,(0,)),(1,(0,1)),(2,(0,2)),(3,(3,))):          # 0部屋 1主人公と机 2電球 3肌
        sel=idx[(r[idx]==k)&~sk[idx]] if k<3 else idx[sk[idx]]
        if not len(sel): continue
        g=np.concatenate([np.arange(offs[p],offs[p+1]) for p in allow]); C=allC[g]; b=near(lab[sel],C); n=np.arange(len(sel)); w=np.ones((len(sel),25),np.float32); L=l[sel]
        w=np.where(use1[sel][:,None],L==1,np.where(use2[sel][:,None],L==2,L==0)).astype(np.float32)+1e-3; cnt=np.zeros((len(sel),len(C)),np.float32)
        for j in range(25): cnt[n,b[:,j]]+=w[:,j]
        v=cnt.argmax(1); share=cnt.max(1)/w.sum(1)
        if k==0: v=np.where((share>=.45)|use1[sel]|use2[sel],v,near(av[sel],C))
        out[sel]=g[v]
    return out.reshape(H,W)
def clean(L,C,upd,av,skl):
    n8=lambda Z: np.stack([np.roll(Z,(dy,dx),(0,1)) for dy in (-1,0,1) for dx in (-1,0,1) if dy or dx])
    for _ in range(2):
        nb=n8(L); near_=(np.sqrt((((C[nb]-C[L][None])*M)**2).sum(-1))<.07).sum(0); e=((C[L]-av)*M); e=np.sqrt((e**2).sum(-1)); en=np.sqrt((((C[nb]-av[None])*M)**2).sum(-1)); j=en.argmin(0)
        L=np.where(upd&(near_==0)&(en.min(0)<e*1.05),np.take_along_axis(nb,j[None],0)[0],L)
        nb=n8(L); s=L>=skl; same=(nb==L).sum(0); cnt=np.stack([((nb==k)).sum(0) for k in range(skl,len(C))]); L=np.where(upd&s&(same<2)&(cnt.max(0)>=3),skl+cnt.argmax(0),L)
    return L
def smooth_glow(L,C,upd):
    """光の中(まわり8つも明るい所)だけ、3x3 の多数決でギザギザをならす"""
    lt=C[:,0]>.86
    for _ in range(2):
        nb=np.stack([np.roll(L,(dy,dx),(0,1)) for dy in (-1,0,1) for dx in (-1,0,1)]); ok=lt[nb].all(0)&upd; best=np.zeros(L.shape,int); bc=np.zeros(L.shape,int)
        for k in range(9): c=(nb==nb[k]).sum(0); m=c>bc; best[m]=nb[k][m]; bc[m]=c[m]
        L=np.where(ok&(bc>=4),best,L)
    return L
def despeckle(L,C,upd,rounds=2,lim=.07):
    for _ in range(rounds):
        nb=np.stack([np.roll(L,1,0),np.roll(L,-1,0),np.roll(L,1,1),np.roll(L,-1,1)]); iso=(nb!=L).all(0)&upd
        d=np.sqrt((((C[nb]-C[L][None])*M)**2).sum(-1)); j=d.argmin(0); L=np.where(iso&(d.min(0)<lim),np.take_along_axis(nb,j[None],0)[0],L)
    return L
redmask=lambda B: (B[...,0]-B[...,1:].max(-1)>70)&(yy>300)
def light(a):
    """止まった下絵 B と実際のコマ I を比べ、1ドットごとに「どの強さの光か」を選ぶ。I = B + g(255-B)。
    23コマ以降は下絵の色あせ(もや)もコマごとに測る"""
    I,B,t=a; I=bilat(I,2,1.4,26.); dk=B.max(-1)<95; g=np.clip((I-B)/(255-B),0,1)[dk]; X=g[np.random.default_rng(0).permutation(len(g))[:20000]].astype(np.float64)
    if t<23: X=X[X.max(1)>.05]
    G=kmeans(X.copy(),np.ones(len(X)),9) if len(X)>200 else np.array([[.3,.25,.15],[.6,.5,.35],[.9,.85,.7]]); G=G[np.argsort(G.sum(1))]
    G=np.vstack([[0,0,0],G,[1,1,.955]]) if t<23 else np.vstack([G,[1,1,.955]]); red=redmask(B); gray=B.mean(-1,keepdims=True); best=None
    for ds in ((0.,) if t<21 else (0.,.15,.3,.45,.6,.75,.9)):
        e=np.min([((I-((B+ds*(gray-B))+s*(255-(B+ds*(gray-B)))))**2).sum(-1) for s in G],0)[red].mean()
        if best is None or e<best[0]: best=(e,ds)
    ds=best[1]; Bd=B+ds*red[...,None]*(gray-B)
    cost=np.stack([np.asarray(Image.fromarray(np.minimum(((I-(Bd+s*(255-Bd)))**2).sum(-1),6000).astype(np.float32),'F').resize((W,H),Image.BOX)) for s in G])
    p=np.pad(cost,((0,0),(1,1),(1,1)),'edge'); ag=sum(w*p[:,1+dy:1+dy+H,1+dx:1+dx+W] for dy,dx,w in ((0,0,1.),(0,1,.5),(0,-1,.5),(1,0,.5),(-1,0,.5),(1,1,.25),(1,-1,.25),(-1,1,.25),(-1,-1,.25)))
    if t<23: ag[0]-=60
    st=ag.argmin(0); q=np.pad(st,1,'edge'); st=np.median(np.stack([q[1+dy:1+dy+H,1+dx:1+dx+W] for dy in (-1,0,1) for dx in (-1,0,1)]),0).astype(int); return st,G.astype(np.float32),ds
def hist(px,pw):
    q=(px/5).round().astype(int); u,c=np.unique(q,axis=0,return_counts=True); return oklab(np.clip(u*5.,0,255))*M,c.astype(np.float64)**pw
def limit(f,keep,n=255):
    """1コマの色数を n 色までに(GIFの上限)。光の当たっていないドットの色はそのまま残す"""
    u,inv,c=np.unique(f.reshape(-1,3),axis=0,return_inverse=True,return_counts=True); inv=inv.reshape(-1)
    if len(u)<=n: return f
    k=np.zeros(len(u),bool); k[np.unique(inv[keep.ravel()])]=True; lab=oklab(u.astype(np.float32)); r=np.flatnonzero(~k); C=kmeans(lab[r].astype(np.float64),c[r].astype(np.float64)**.6,max(8,n-k.sum()),it=12)
    a=((lab[r][:,None]-C[None])**2).sum(-1).argmin(1); v=u.astype(np.float32).copy()
    for j in np.unique(a): s=r[a==j]; v[s]=u[s[c[s].argmax()]]
    return v[inv].reshape(f.shape).astype(np.uint8)
def main():
    t0=time.time(); A=frames(); log=lambda s: print('%5.1f秒 %s'%(time.time()-t0,s),flush=True)
    P=potts(A[:LAST+1],1600.); P[LAST]=np.where(BURST[...,None],(A[20]+A[21])/2,P[LAST]); log('ノイズ取り')
    upd=[np.ones((H,W),bool)]
    for t in range(1,LAST+1):
        d=np.abs(P[t]-P[t-1]).max(-1); q=np.pad(d,1,'edge'); q=np.max([q[1+dy:641+dy,1+dx:361+dx] for dy in (-1,0,1) for dx in (-1,0,1)],0)
        u=dot(q>10,.12)|(t==9)&(FGD['B']!=FGD['A']); upd.append(u&BUD if t>=LIT0 else u)
    with Pool(4) as po:
        R=po.map(prep,[(P[t],t) for t in range(LAST+1)],1); log('色寄せ・平滑・線')
        sm=lambda t: np.clip(rs(R[t][0],(W,H)),0,255); pick=(0,4,9,12); game=np.array([G_(k) for k in GAME],np.float32)
        bg=np.concatenate([sm(t)[~(FGD[POSE(t)]|(BUD if t>=9 else False))] for t in pick]); fg=np.concatenate([sm(t)[FGD[POSE(t)]] for t in (0,3,6,9,12)]); bu=np.concatenate([sm(t)[BUD] for t in (10,11,13,16,18,20)])
        Cb=kmeans(*hist(bg,.42),64)/M; Ch=kmeans(*hist(fg,.36),56)/M; Cu=kmeans(*hist(bu,.42),44)/M; d=np.sqrt((((Ch[:,None]-game[None])*M)**2).sum(-1)).min(1); Ch=np.vstack([Ch[d>.03],game])
        s,c,h=G_('skin'),G_('cheek'),G_('skinSh'); Cs=np.stack([s,s+.5*(c-s),c,s+.5*(h-s),h,s+1.5*(h-s)]); pals=[p.astype(np.float32) for p in (Cb,Ch,Cu,Cs)]; C=np.vstack(pals); rgb=np.clip(np.round(okrgb(C)),0,255); log('色 部屋%d 主人公と机%d 電球%d 肌%d'%tuple(map(len,pals)))
        reg=[np.where(FGD[POSE(t)],1,np.where(BUD&(t>=9),2,0)) for t in range(LAST+1)]
        avn=[oklab(np.clip(rs(R[t][3],(W,H)),0,255)) for t in range(LAST+1)]; skl=sum(map(len,pals[:3]))
        V=po.map(vote,[(R[t][0],R[t][1],R[t][2],pals,reg[t],upd[t]) for t in range(LAST+1)],1); Vn=po.map(vote,[(R[t][3],R[t][4],R[t][5],pals,reg[t],upd[t]&MOD) for t in range(LAST+1)],1); log('ドットの色決め')
        Bs=np.where(BURST[...,None],P[LAST],P[LIT0-1]); ts=range(LIT0,T); S_=po.map(light,[(A[t],np.where(BURST[...,None],P[t],Bs) if t<LAST else Bs,t) for t in ts],1); log('光 色あせ '+' '.join('%d:%.2f'%(t,s[2]) for t,s in zip(ts,S_) if s[2]))
    RED=dot(redmask(Bs),.3); GOUT=[~dot(glass(t)) for t in range(LAST+1)]
    L=[]
    for t in range(LAST+1):
        v=np.where(MOD&(t>0),Vn[t],V[t]); v=np.where(upd[t],v,L[-1]) if t else v; v=despeckle(clean(v,C,upd[t],avn[t],skl),C,upd[t]); L.append(smooth_glow(v,C,upd[t]&BUD&GOUT[t]) if t>=9 else v)
    fr=[rgb[l].astype(np.uint8) for l in L[:LIT0]]
    for t,(st,gs,ds) in zip(ts,S_):
        base=rgb[np.where(BUD,L[min(t,LAST)],L[LIT0-1])]; base=base+ds*RED[...,None]*(base.mean(-1,keepdims=True)-base)
        if t<LAST: st=np.where(BUD,0,st)
        fr.append(limit(np.clip(np.round(base+gs[st]*(255-base)),0,255).astype(np.uint8),(st==0) if t<23 else np.zeros((H,W),bool)))
    log('完了'); return np.stack(fr)
def sheet(fr):
    """30コマを6列に並べ、31枚目に「光の無い部屋」を置く"""
    o=np.zeros((H*6,W*6,3),np.uint8)
    for i,f in enumerate(list(fr)+[fr[11:].min(0)]): o[(i//6)*H:(i//6+1)*H,(i%6)*W:(i%6+1)*W]=f
    return o
if __name__=='__main__':
    new=sheet(main())
    if '--write' in sys.argv:
        os.makedirs(os.path.dirname(OUT),exist_ok=True); b=io.BytesIO(); Image.fromarray(new).save(b,'WEBP',lossless=True,quality=100,method=6)
        assert (np.asarray(Image.open(io.BytesIO(b.getvalue())).convert('RGB'))==new).all(); open(OUT,'wb').write(b.getvalue()); print('書き出し',os.path.relpath(OUT,ROOT),len(b.getvalue())//1024,'KB')
    else:
        old=np.asarray(Image.open(OUT).convert('RGB')); n=int((old!=new).any(-1).sum()) if old.shape==new.shape else -1; print('いまの絵とちがうドット:',n); sys.exit(n!=0)
