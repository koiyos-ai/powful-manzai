# -*- coding: utf-8 -*-
"""タイトル画面の動く絵(images/title/)を、ユーザーが Gemini で作った GIF 2本とゲームの立ち絵からドット絵にする。生成AIは使わない。
  原画: images/parts/title_seriagari_source.gif(せり上がり・360×640・30コマ) / title_miage_source.gif(見上げ・同)
  python3 tools/title/build_title.py [出力先] [部品…]     … 出力先を省くと images/title/。部品を書くと、それだけ作る(gif / retro / kiri / kumo)
できあがり(どれも 216 ドット幅の画面に置く大きさ。画面の幅に合わせて拡大する。題字は build_logo.py):
  gif … seriagari.webp = せり上がり。216×384 のコマを6列に並べたもの(29・30コマ目は矢田が白く透けているので使わない)
        miage.png      = 見上げの1枚(平成レトロが出る前の1コマ目)
  kiri … miage_fg.png  = miage.png から、二人・マイク・舞台を切り抜いたもの。夜空と題字の手前に重ねる
  retro … retro.png    = 空に浮かぶ平成レトロ(左が枚方・右が竹田)。ゲームの立ち絵 images/px2 と真剣な顔のプレートをそのまま使い、1.2倍にして、
                         青白く・うっすらと透かし、胸から下は点を間引いて消す(2026-12-29ユーザー決定「もっと薄く、概念上の大いなる敵とみえるように」)。立ち絵を直したら、これを作り直す
  kumo … kumo.png      = 舞台の後ろの雲海。上半分が遠い雲、下半分が近い雲。横につながるので、少しずつ流せる
GIF の直し方:
1) ざらつき(色数を減らしたときの点々)を、輪郭を残すぼかしで消す
2) 216 幅に縮める。細い輪郭線が消えないよう、暗い線のある所は暗い色を優先する
3) 決まった色数だけで塗る。前のコマと近い色なら前の色のままにして、ちらつきを抑える
4) 光がともり始める5コマは、舞台の下の光の芯が灰色なので、同じ明るさの金色に替える"""
import os, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..')
SRC=lambda n: os.path.join(ROOT,'images/parts',n)
W,H=216,384; USE=28; COLS=6
M1=np.array([[.4122214708,.5363325363,.0514459929],[.2119034982,.6806995451,.1073969566],[.0883024619,.2817188376,.6299787005]],np.float32)
M2=np.array([[.2104542553,.7936177850,-.0040720468],[1.9779984951,-2.4285922050,.4505937099],[.0259040371,.7827717662,-.8086757660]],np.float32)
def oklab(rgb):
    c=rgb.astype(np.float32)/255; c=np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4); return (np.cbrt(c@M1.T)@M2.T).astype(np.float32)
def okrgb(lab):
    c=np.clip(((lab@np.linalg.inv(M2).T)**3)@np.linalg.inv(M1).T,0,1); c=np.where(c<=.0031308,c*12.92,1.055*c**(1/2.4)-.055); return np.clip(np.round(c*255),0,255).astype(np.uint8)
def frames(name):
    g=Image.open(SRC(name)); F=[]
    for i in range(g.n_frames): g.seek(i); F.append(np.asarray(g.convert('RGB')))
    return F
def bilat(im,r=2,ss=1.5,sr=.055):
    p=np.pad(im,((r,r),(r,r),(0,0)),'edge'); num=np.zeros_like(im); den=np.zeros(im.shape[:2]+(1,),np.float32)
    for dy in range(-r,r+1):
        for dx in range(-r,r+1):
            q=p[r+dy:r+dy+im.shape[0],r+dx:r+dx+im.shape[1]]
            w=np.exp(-(dy*dy+dx*dx)/(2*ss*ss)-((q-im)**2).sum(-1,keepdims=True)/(2*sr*sr)); num+=q*w; den+=w
    return num/den
def rs(im,f): return np.stack([np.asarray(Image.fromarray(im[...,c].astype(np.float32),'F').resize((W,H),f)) for c in range(3)],-1)
def suit(lab):
    """光の筋が主人公の前を横切ると、赤いスーツが白っぽい桃色の帯になる。赤い色の所だけ、もとの赤に戻す"""
    L,A,B=lab[...,0],lab[...,1],lab[...,2]; c=np.hypot(A,B); h=np.degrees(np.arctan2(B,A))
    k=np.clip((c-.075)/.03,0,1)*np.clip((L-.50)/.04,0,1)*np.clip((.72-L)/.03,0,1)*np.clip((h-8)/6,0,1)*np.clip((50-h)/6,0,1)
    t=np.stack([.535+(L-.535)*.25,np.full_like(L,.178),np.full_like(L,.098)],-1); o=lab.copy(); k=k[...,None]
    return o*(1-k)+t*k
def small(rgb):
    lab=suit(bilat(bilat(oklab(rgb)))); a=rs(lab,Image.BOX); s=rs(lab,Image.LANCZOS)
    L=lab[...,0]; h,w=L.shape                                   # 暗い線: まわり3×3の最小値を縮めたものと平均の差が大きい所
    p=np.pad(L,1,'edge'); lo=np.min([p[1+y:1+y+h,1+x:1+x+w] for y in(-1,0,1) for x in(-1,0,1)],0)
    lo=np.asarray(Image.fromarray(lo.astype(np.float32),'F').resize((W,H),Image.BOX))
    k=np.clip((a[...,0]-lo-.10)/.25,0,1)*np.clip((a[...,0]-.30)/.15,0,1); o=s.copy(); o[...,0]-=k*(a[...,0]-lo)*.35
    return o
def kmeans(X,k,it=30,seed=1):
    rng=np.random.default_rng(seed); C=X[[rng.integers(len(X))]]; d=((X-C[0])**2).sum(1)
    for _ in range(k-1):
        C=np.vstack([C,X[rng.choice(len(X),p=d/d.sum())]]); d=np.minimum(d,((X-C[-1])**2).sum(1))
    for _ in range(it):
        a=near(X,C)[0]
        for j in range(k):
            m=a==j
            if m.any(): C[j]=X[m].mean(0)
    return C
def near(X,C):
    i=[];d=[]
    for x in np.array_split(X,max(1,len(X)//40000)):
        q=((x[:,None]-C[None])**2).sum(-1); j=q.argmin(1); i.append(j); d.append(q[np.arange(len(j)),j])
    return np.concatenate(i),np.concatenate(d)
SC=np.array([1,1.6,1.6],np.float32)                              # 色味のちがいを明るさより重く見る
BAYER=np.tile((np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]],np.float32)+.5)/16-.5,(H//4,W//4))
def paint(S,k,hold=.0004):
    X=np.concatenate([s.reshape(-1,3) for s in S])*SC; rng=np.random.default_rng(3)
    dark=X[:,0]<.20; pick=rng.choice(np.where(~dark)[0],50000)          # 黒い空に色数を取られないよう、暗い所は別に段を決める
    q=np.linspace(0,.20,9)[1:]; d2=X[dark]; D=np.array([np.median(d2[np.abs(d2[:,0]-v).argsort()[:3000]],0) for v in q]); D[:,0]=q
    C=np.vstack([kmeans(X[pick],k),D,np.zeros((1,3))]).astype(np.float32); out=[]; prev=None
    for s in S:
        s=s.copy(); L=s[...,0]; s[...,0]=L+BAYER*.024*np.clip((.30-L)/.10,0,1)*np.clip(L/.03,0,1)      # 暗い所の段の境目は、市松の点でなじませる
        x=s.reshape(-1,3)*SC; i,d=near(x,C)
        if prev is not None:
            e=((x-C[prev])**2).sum(1); i=np.where(e<d+hold,prev,i)
        out.append(i.reshape(H,W)); prev=i
    P=okrgb(C/SC)
    return np.stack(out),P
DOT=(np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]],np.float32)+.5)/16
tile=lambda h,w: np.tile(DOT,(h//4+1,w//4+1))[:h,:w]
def twice(p):
    """ドット絵のななめの線をなめらかにしながら2倍にする"""
    q=np.pad(p,((1,1),(1,1),(0,0)),'edge'); E,U,D,L,R=q[1:-1,1:-1],q[:-2,1:-1],q[2:,1:-1],q[1:-1,:-2],q[1:-1,2:]; eq=lambda a,b:(a==b).all(-1)
    c=~eq(U,D)&~eq(L,R); w=lambda k,v: np.where((c&k)[...,None],v,E); o=np.zeros((p.shape[0]*2,p.shape[1]*2,4),p.dtype)
    o[::2,::2],o[::2,1::2],o[1::2,::2],o[1::2,1::2]=w(eq(L,U),L),w(eq(U,R),R),w(eq(L,D),L),w(eq(D,R),R); return o
def fit(p,h,w):
    """縮める。1ドットに重なる3×3点のうち、いちばん多い色を選ぶ"""
    k=(p.astype(np.int64)*np.array([1<<24,1<<16,1<<8,1])).sum(-1); at=lambda n,m: ((np.arange(n)[:,None]+(np.arange(3)+.5)/3)*m/n).astype(int)
    s=k[at(h,p.shape[0])[:,None,:,None],at(w,p.shape[1])[None,:,None,:]].reshape(h,w,9); n=(s[...,None]==s[...,None,:]).sum(-1); n[...,4]+=1
    b=np.take_along_axis(s,n.argmax(-1)[...,None],-1)[...,0]; return np.stack([(b>>q)&255 for q in(24,16,8,0)],-1).astype(np.uint8)
RX,RY=102,4                                                       # 枚方から見た竹田の位置(右へ・上へ)。title.html の置き方と同じにする
def retro(out,scale=1.2,usu=.34):
    cells=[]; front=None; px=lambda n: Image.open(os.path.join(ROOT,'images/px2',n+'.png')).convert('RGBA')
    for n in('hirakata','takeda'):
        b=px(n+'_base'); b.alpha_composite(px(f'face_{n}_shinken')); p=np.array(b.crop((36,4,160,164))); on=p[...,3:]>127; p=np.where(on,p,0); p[...,3:]=on*255
        q=fit(twice(twice(p)),round(160*scale),round(124*scale)); c=q[...,:3].astype(float); m=q[...,3]>0; L=c@np.array([.3,.59,.11])/255; h,w=m.shape
        c=np.stack([np.interp(L,[0,.10,.2,.45,.78,1],k) for k in([10,30,54,92,164,228],[18,48,84,142,206,244],[52,104,156,214,255,255])],-1)*.9+c*.1        # 明るさだけを残して青白く
        v=np.clip((h-6-np.arange(h)[:,None])/96,0,1)*np.ones((1,w)); v=np.clip(np.floor(v*7+tile(h,w))/7,0,1)                                          # 下へ行くほど点を間引く
        e=np.zeros_like(m)
        for d,x in((1,0),(-1,0),(0,1),(0,-1)): e|=np.roll(np.roll(m,d,0),x,1)
        e&=~m; e[[0,-1]]=False; e[:,[0,-1]]=False; c[e]=(150,205,255); al=np.where(m,usu,e*.5)*v      # 外側に1ドットの淡い光
        if front is None: front=m|e
        else: al[RY:,:w-RX][front[:h-RY,RX:]]=0               # 竹田は、手前の枚方と重なる所を抜く(透けて二重に見えないように)
        cells.append(np.dstack([np.clip(c,0,255),al*255]).astype(np.uint8))
    Image.fromarray(np.concatenate(cells,1),'RGBA').save(os.path.join(out,'retro.png'),optimize=True)
def parts(m):
    """つながった点のかたまりに分ける"""
    seen=np.zeros_like(m); o=[]
    for y,x in zip(*np.where(m)):
        if seen[y,x]: continue
        seen[y,x]=True; st=[(y,x)]; c=[]
        while st:
            v,u=st.pop(); c.append((v,u))
            for q,w in((v+1,u),(v-1,u),(v,u+1),(v,u-1)):
                if 0<=q<H and 0<=w<W and m[q,w] and not seen[q,w]: seen[q,w]=True; st.append((q,w))
        o.append(tuple(np.array(c).T))
    return o
def kiri(out):
    a=np.asarray(Image.open(os.path.join(out,'miage.png')).convert('RGB')).astype(int); R,G,B=a[...,0],a[...,1],a[...,2]; mx=a.max(-1); Y,X=np.mgrid[0:H,0:W]
    box=lambda *q: np.any([(X>=x0)&(X<x1)&(Y>=y0)&(Y<y1) for x0,y0,x1,y1 in q],0); near8=lambda m: sum(np.roll(np.roll(m,y,0),x,1).astype(int) for y in(-1,0,1) for x in(-1,0,1))
    head=box((22,176,80,227),(22,227,65,231),(138,146,206,213))                                                 # 矢田と主人公の頭
    m=(mx>=24)&(R-B<=12)&(head|box((96,200,121,232),(105,232,112,288),(96,286,121,294),(30,286,80,302),(138,284,192,304)))     # 灰色っぽい暗い色: 髪・マイク・靴だけ
    m|=head&(Y<206)&(mx>=24)|(B>R+8)&(B>=24)|(R-G>=24)&(R>=44)|((R*3+G*6+B)>=620); m[:146]=False; m&=near8(m)>=4                          # 青・赤・明るい所
    for c in parts(m):
        if len(c[0])<200: m[c]=False
    for c in parts(~m):
        if len(c[0])<45: m[c]=True
    m|=Y>=294+.00178*(X-108.)**2; m&=near8(m)>3                                                  # 舞台のふちから下は全部
    Image.fromarray(np.dstack([a,m*255]).astype(np.uint8),'RGBA').save(os.path.join(out,'miage_fg.png'),optimize=True)
def kumo(out,w=432,h=64,seed=14):
    """大きなかたまりを並べ、その両肩に小さな丸を足す。上のふちだけを明るくし、下は1つの色にとかす"""
    rng=np.random.default_rng(seed); Y,X=np.mgrid[0:h,0:w].astype(np.float32); o=np.zeros((h*2,w,4),np.uint8)
    for L,(base,cols) in enumerate([(38,'ffe6ac f9bd72 e08d68 b46c78 82587f 5a4880 413d78'),(42,'c2bdf0 8a8ed6 5f6cba 43539c 2e3f80 213065 172150')]):
        P=[]
        for k in range(5):
            c=(k+.5)*w/5+rng.uniform(-16,16); r=rng.uniform(17,26); wide=rng.uniform(.9,1.4); P.append((c,base,r,1.25))
            for sg in(-1,1):
                x,q=c,r
                for _ in range(3): x+=sg*q*rng.uniform(.8,1.1)*wide; q=max(q*rng.uniform(.62,.82),8); P.append((x,base+rng.uniform(-1,4),q,1.25))
        S=np.full((h,w),-1.,np.float32)
        for x,y,r,e in sorted(P,key=lambda p:p[1]-p[2]):
            dx=np.abs(X-x%w); dx=np.minimum(dx,w-dx)/e; t=np.round(y-np.sqrt(np.maximum(0,r*r-dx*dx))); z=(Y-t)/(r*.62)+(dx/r)**2*.28; S=np.where((dx<r)&(Y>=t)&((S<0)|(z<S)|(z<.42)),np.clip(z,0,1),S)
        S=np.where((Y>=base+4)&(S<0),1,S); C=np.array([[int(c[i:i+2],16) for i in(0,2,4)] for c in cols.split()]); lv=np.clip(np.clip(S,0,1)**.62*6+(tile(h,w)-.5)*.95,0,6).round().astype(int)
        o[L*h:(L+1)*h]=np.dstack([C[lv],(S>=0)*255])
    Image.fromarray(o,'RGBA').save(os.path.join(out,'kumo.png'),optimize=True)
def gif(out):
    a=frames('title_seriagari_source.gif')[:USE]; b=frames('title_miage_source.gif')[:1]
    with Pool(4) as p: S=p.map(small,a+b)
    ia,Pa=paint(S[:USE],56); ib,Pb=paint(S[USE:],64)
    C=Pa.astype(float); L=C@np.array([.3,.59,.11]); sa=1-C.min(-1)/np.maximum(C.max(-1),1); kin=np.where((sa>.42)&(C[:,0]>C[:,1])&(C[:,1]-C[:,2]>(C[:,0]-C[:,2])*.42))[0]
    to=np.array([kin[np.abs(L[kin]-v).argmin()] if q<=.42 and 24<v<215 else i for i,(v,q) in enumerate(zip(L,sa))])
    for i in range(1,6): b=ia[i][330:,60:166]; b[:]=to[b]                                    # 光がともり始めるコマは、舞台の下の光の芯が灰色なので、同じ明るさの金色にする
    rows=-(-USE//COLS); sh=np.zeros((rows*H,COLS*W,3),np.uint8)
    for i in range(USE): y,x=i//COLS*H,i%COLS*W; sh[y:y+H,x:x+W]=Pa[ia[i]]
    Image.fromarray(sh).save(os.path.join(out,'seriagari.webp'),lossless=True,quality=100,method=6)
    Image.fromarray(Pb[ib[0]]).save(os.path.join(out,'miage.png'),optimize=True)
def main(out,*only):
    os.makedirs(out,exist_ok=True)
    for n,f in (('gif',gif),('kiri',kiri),('retro',retro),('kumo',kumo)):                         # kiri は miage.png から作るので gif の後
        if not only or n in only: f(out)
    for f in ('seriagari.webp','miage.png','miage_fg.png','retro.png','kumo.png'):
        if os.path.exists(os.path.join(out,f)): print(f,os.path.getsize(os.path.join(out,f))//1024,'KB')
if __name__=='__main__': main(*(sys.argv[1:] or [os.path.join(ROOT,'images/title')]))
