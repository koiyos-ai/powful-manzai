# -*- coding: utf-8 -*-
"""タイトル画面の動く絵(images/title/)を、ユーザーが Gemini で作った GIF 2本からドット絵にする。生成AIは使わない。
  原画: images/parts/title_seriagari_source.gif(せり上がり・360×640・30コマ) / title_miage_source.gif(見上げ・同)
  python3 tools/title/build_title.py [出力先]     … 出力先を省くと images/title/
できあがり(どれも 216 ドット幅。画面の幅に合わせて拡大する):
  seriagari.webp … せり上がり。216×384 のコマを6列に並べたもの(29・30コマ目は矢田が白く透けているので使わない)
  miage.png      … 見上げの1枚(平成レトロが出る前の1コマ目)
  retro.png      … 平成レトロのバストアップ(2026-12-29ユーザー決定)。ゲームの立ち絵 images/px2 をそのまま使い、上のふちに金色の光を足し、下の端だけ暗さの段で黒に沈める。
                   左から 枚方(目を開く)・枚方(閉じる)・竹田(開く)・竹田(閉じる)。立ち絵を直したら、これを作り直す
1) GIF のざらつき(色数を減らしたときの点々)を、輪郭を残すぼかしで消す
2) 216 幅に縮める。細い輪郭線が消えないよう、暗い線のある所は暗い色を優先する
3) 決まった色数だけで塗る。前のコマと近い色なら前の色のままにして、ちらつきを抑える"""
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
RX,RY,RW,RH=40,4,116,140                                         # 立ち絵(192×192)から切り出す所
def retro(out):
    sh=Image.new('RGBA',(RW*4,RH)); px=lambda n: Image.open(os.path.join(ROOT,'images/px2',n+'.png')).convert('RGBA')
    y=np.arange(RH)[:,None]; by=np.tile(BAYER[:4,:4]*.16,(RH//4+1,RW//4+1))[:RH,:RW]
    v=np.clip((RH-3-y)/34,0,1)*np.ones((1,RW)); dim=np.where((v>=1)|(v<=.1),np.floor(v),np.clip(np.round((v+by)*7)/7,0,1))[...,None]                  # 胸から下は、段を付けて黒に沈める
    rim=np.clip(np.round((1-(y-8)/86)*5)/5,0,1)[...,None]*np.ones((1,RW,1))                 # 上から当たる光のふち。下へ行くほど弱い
    for k,(n,f) in enumerate([('hirakata',''),('hirakata','relax'),('takeda',''),('takeda','relax')]):
        b=px(n+'_base')
        if f: b.alpha_composite(px(f'face_{n}_{f}'))
        a=np.array(b.crop((RX,RY,RX+RW,RY+RH))).astype(float); m=a[...,3]>127; g=np.zeros_like(m)
        for d,x in((1,0),(1,1),(1,-1),(0,1),(0,-1)): g|=np.roll(np.roll(m,-d,0),x,1)         # 絵の外側に1ドット(上と左右)
        g&=~m; g[-1]=False; a[...,:3]*=dim; a[...,3]=np.where(m,255,0); a[g]=np.concatenate([np.array([214,160,84])*rim[g],np.full((g.sum(),1),255.)],1)
        sh.paste(Image.fromarray(np.uint8(np.clip(a,0,255))),(k*RW,0))
    sh.save(os.path.join(out,'retro.png'),optimize=True)
def main(out):
    os.makedirs(out,exist_ok=True); retro(out)
    a=frames('title_seriagari_source.gif')[:USE]; b=frames('title_miage_source.gif')[:1]
    with Pool(4) as p: S=p.map(small,a+b)
    ia,Pa=paint(S[:USE],56); ib,Pb=paint(S[USE:],64)
    rows=-(-USE//COLS); sh=np.zeros((rows*H,COLS*W,3),np.uint8)
    for i in range(USE): y,x=i//COLS*H,i%COLS*W; sh[y:y+H,x:x+W]=Pa[ia[i]]
    Image.fromarray(sh).save(os.path.join(out,'seriagari.webp'),lossless=True,quality=100,method=6)
    Image.fromarray(Pb[ib[0]]).save(os.path.join(out,'miage.png'),optimize=True)
    for f in ('seriagari.webp','miage.png','retro.png'): print(f,os.path.getsize(os.path.join(out,f))//1024,'KB')
if __name__=='__main__': main(sys.argv[1] if len(sys.argv)>1 else os.path.join(ROOT,'images/title'))
