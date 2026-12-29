# -*- coding: utf-8 -*-
"""タイトル画面の題字・リボン・開始の札(images/title/)を、筆文字のフォントから作る。生成AIは使わない。
  python3 tools/title/build_logo.py フォント.ttf [出力先]     … 出力先を省くと images/title/
フォント: Yuji Syuku(Google Fonts・SIL Open Font License 1.1)。リポジトリには入れていない。使う字だけの小さなファイルで足りる:
  1) https://fonts.googleapis.com/css2?family=Yuji+Syuku&text=漫才の頂き芸人育成ゲームタップではじめる を開く
  2) 出てきた https://fonts.gstatic.com/… の ttf を保存して、上の「フォント.ttf」に渡す
できあがり(題字はドットではなく、高い解像度の絵。2026-12-29ユーザー決定「筆文字のような迫力あるフォントで。赤や金を使って派手に。ドット文字じゃなくていい」):
  logo1.webp … 「漫才の」。金の字に、赤と金のふち    logo2.webp … 「頂き」。赤の字に、太い金のふち(logo1 の上に重ねる)
  logo_mask.webp … 字の面だけの型(字の上を光が走る演出に使う)
  ribbon.webp … 「芸人育成ゲーム」のリボン            start.webp … 「タップではじめる」の札
1) 字を1つずつ大きさと位置を決めて並べ、少し右上がりに傾ける(字組みは L1・L2)
2) 線の向きを調べ、その向きに流したノイズで筆の毛のすじを描く。はらいの先(D1・D2)は、すじを抜いてかすれさせる
3) 字からの距離で、ふちを何重にも付ける。下へずらして重ね、厚みにする"""
import os, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..')
W,H,SS=1240,840,2; FONT=OUT=None                                 # できあがりの大きさ / 描くときの倍率
OY=30
#     字  中心x,y  幅  高さ  傾き  斜め
L1=[('漫',252,205,446,356,3,.06),('才',664,195,430,368,3,.06),('の',1026,240,305,250,3,.06)]
L2=[('頂',440,570,664,430,3,.06),('き',985,558,440,432,3,.06)]
#  かすれる所: x,y,半径,強さ
D1=[(455,322,95,1),(985,360,120,1),(205,365,80,.8),(430,370,80,.8),(1130,300,70,.7),(880,110,60,.6),(60,330,60,.7)]
D2=[(1070,745,130,1.05),(390,755,85,.95),(760,755,70,.7),(150,690,80,.8),(990,625,70,.8),(1180,380,70,.7),(330,585,60,.6)]
RED2=[(0,'#2a0206'),(1,'#120002')]; WINE=[(0,'#5a0508'),(1,'#380005')]
STYLE={                                                           # ふち(字からの距離, 上から下への色)・面の色・すじの色・影の色・光と影の強さ
 'gold':([(54,RED2),(46,[(0,'#fff3a8'),(.45,'#e09a1a'),(.7,'#b86a0a'),(1,'#ffd257')]),(38,[(0,'#ff4a26'),(.4,'#e01414'),(1,'#90000f')]),(16,WINE)],
         [(0,'#fff6b8'),(.16,'#ffea6a'),(.40,'#ffc522'),(.56,'#f28e08'),(.63,'#dc6c02'),(.69,'#ffbe28'),(.85,'#ffe25c'),(1,'#fff3a4')],(112,18,0),(176,74,0),.72,.55),
 'red':([(54,RED2),(46,[(0,'#fffbe0'),(.35,'#ffd84e'),(.62,'#d98a12'),(1,'#ffe27a')]),(24,[(0,'#8a3a00'),(1,'#5a1c00')]),(20,[(0,'#fffef0'),(.5,'#ffe27a'),(1,'#fff6c0')]),(12,WINE)],
        [(0,'#ff6a3a'),(.22,'#ff3420'),(.55,'#e40f14'),(.78,'#b80014'),(1,'#d81c1c')],(64,0,6),(96,0,10),.44,.60)}
rgb=lambda c: [int(c[i:i+2],16) for i in(1,3,5)]
def ramp(v,stops):
    xs=[s[0] for s in stops]; c=np.array([rgb(s[1]) for s in stops],np.float32); return np.stack([np.interp(v,xs,c[:,k]) for k in range(3)],-1).astype(np.float32)
def gauss(a,s):
    r=int(s*3)+1; k=np.exp(-np.arange(-r,r+1)**2/(2*s*s)); k/=k.sum()
    def c(a):
        n=a.shape[0]; N=n+4*r; return np.fft.irfft(np.fft.rfft(np.pad(a,((r,r),(0,0)),'edge'),axis=0,n=N)*np.fft.rfft(k,n=N)[:,None],axis=0,n=N)[2*r:2*r+n].astype(np.float32)
    return c(c(a.astype(np.float32)).T).T
def dist(m,R):
    """m が True の所までの距離(R まで)"""
    h,w=m.shape; g=np.where(m,0,R+1).astype(np.float32)
    for y in range(1,h): g[y]=np.minimum(g[y],g[y-1]+1)
    for y in range(h-2,-1,-1): g[y]=np.minimum(g[y],g[y+1]+1)
    g=g*g; o=g.copy()
    for d in range(1,R+1): o[:,d:]=np.minimum(o[:,d:],g[:,:-d]+d*d); o[:,:-d]=np.minimum(o[:,:-d],g[:,d:]+d*d)
    return np.sqrt(o)
def over(dst,c,a):
    a=a[...,None]; da=dst[...,3:]; oa=a+da*(1-a); dst[...,:3]=np.where(oa>0,(c*a+dst[...,:3]*da*(1-a))/np.maximum(oa,1e-6),0); dst[...,3:]=oa
sm=lambda d,t,w=2.2: np.clip((t-d)/w+.5,0,1)                      # 距離 t までを塗る(境目はなめらかに)
def hake(m,n=60):
    """筆の毛のすじ。線の向きに沿って流したノイズと、向きのそろい具合を返す"""
    s=2; big=(m.shape[1],m.shape[0]); m=m[::s,::s].astype(np.float32); gy,gx=np.gradient(gauss(m,5)); a,b,c=gauss(gx*gx,13),gauss(gy*gy,13),gauss(gx*gy,13)
    th=.5*np.arctan2(2*c,a-b)+np.pi/2; vx,vy=np.cos(th),np.sin(th); coh=np.sqrt((a-b)**2+4*c**2)/(a+b+1e-7); h,w=m.shape
    N=gauss(np.random.default_rng(5).standard_normal((h,w)),.8); N/=N.std(); acc=N.copy(); Y,X=np.mgrid[0:h,0:w].astype(np.float32); ix=lambda v,k: np.clip(v.round().astype(int),0,k-1)
    for sg in(1,-1):
        x,y,px,py=X.copy(),Y.copy(),vx*sg,vy*sg
        for _ in range(n):
            i,j=ix(y,h),ix(x,w); dx,dy=vx[i,j],vy[i,j]; f=np.where(dx*px+dy*py<0,-1,1); px,py=dx*f,dy*f; x+=px; y+=py; acc+=N[ix(y,h),ix(x,w)]
    acc/=acc[m>0].std(); up=lambda a: np.asarray(Image.fromarray(a.astype(np.float32),'F').resize(big,Image.BICUBIC)); return up(acc),np.clip(up(coh),0,1)
def line(L):
    out=np.zeros((H*SS,W*SS),bool); F=ImageFont.truetype(FONT,1300)
    for ch,cx,cy,w,h,rot,sh in L:
        g=Image.new('L',(2000,2200),0); ImageDraw.Draw(g).text((250,150),ch,font=F,fill=255); w,h=w*SS,h*SS; g=g.crop(g.getbbox()).resize((w,h),Image.LANCZOS)
        p=Image.new('L',(int(w*1.6),int(h*1.6)),0); p.paste(g,(int(w*.3),int(h*.3))); p=p.transform(p.size,Image.AFFINE,(1,sh,-sh*p.size[1]/2,0,1,0),Image.BICUBIC).rotate(rot,Image.BICUBIC)
        q=Image.new('L',(W*SS,H*SS),0); q.paste(p,(int(cx*SS-p.size[0]/2),int((cy+OY)*SS-p.size[1]/2))); out|=np.asarray(q)>127
    return out
def letters(L,kind,dry):
    m=line(L); rims,face,base,shade,hiK,loK=STYLE[kind]; FAT=8; D=gauss(dist(m,100),1.3); I=gauss(dist(~m,44),1.1); s,coh=hake(m); hh,ww=m.shape
    Y,X=np.mgrid[0:hh,0:ww].astype(np.float32); ys,xs=np.where(m.any(1))[0],np.where(m.any(0))[0]; v=np.clip((Y-ys[0])/(ys[-1]-ys[0])+.05*np.sin((X-xs[0])/(xs[-1]-xs[0])*6.3),0,1)
    out=np.zeros(m.shape+(4,),np.float32); ext=sm(D,54); deep=np.zeros_like(ext)
    for k in range(0,30,2): deep[k:]=np.maximum(deep[k:],ext[:hh-k])                          # 厚み
    over(out,ramp(v,[(0,'#52030a'),(1,'#1a0004')]),deep)
    for t,c in rims: over(out,ramp(v,c),sm(D,t))
    c=ramp(v,face); gy,gx=np.gradient(gauss(np.clip(I/13,0,1),2.2)); q=np.sqrt(gx*gx+gy*gy)+.03; li=(gx*.5+gy*.86)/q*np.clip(q*9,0,1)          # ふちの丸み(左上から光)
    hi,lo=np.clip(-li,0,1)[...,None]*hiK,np.clip(li,0,1)[...,None]*loK; c=c*(1-hi)+np.array([255,252,232],np.float32)*hi; c=c*(1-lo)+np.array(shade,np.float32)*lo
    dr=np.zeros_like(D)
    for x,y,r,k in dry: dr=np.maximum(dr,k*np.exp(-((X-x*SS)**2+(Y-(y+OY)*SS)**2)/(r*SS)**2))
    st=(np.clip((s*np.clip(coh*1.6,0,1)-.9)/.7,0,1)*.42)[...,None]; c=c*(1-st)+np.array(base,np.float32)*st
    hole=np.clip((s+dr*3.1-2.0)/.35,0,1)*np.clip(coh*2,0,1)*(dr>.02); over(out,np.clip(c,0,255),sm(D,FAT)*(1-hole)); return out,sm(D,FAT),sm(D,54)
def text(s,size,track,bold):
    F=ImageFont.truetype(FONT,size); im=Image.new('L',(size*(len(s)+3),size*2),0); d=ImageDraw.Draw(im); x=size
    for ch in s: d.text((x,size*.3),ch,font=F,fill=255,stroke_width=bold,stroke_fill=255); x+=F.getlength(ch)+track
    return im.crop(im.getbbox())
def start():
    w,h=1500,300; o=np.zeros((h,w,4),np.float32); Y,X=np.mgrid[0:h,0:w].astype(np.float32); v=(Y-30)/(h-60)
    def fuda(g): dy=np.abs(Y-h/2); return gauss(((dy<=h/2-30-g)&(np.abs(X-w/2)-(w/2-40-g)<=-dy*.55)).astype(np.float32),1.2)              # 左右がとがった札
    for g,c in [(0,RED2),(8,[(0,'#fff6c0'),(.4,'#ffcf4a'),(.55,'#c47a10'),(1,'#ffe38a')]),(20,WINE),(27,[(0,'#e8261c'),(.48,'#b40c14'),(.52,'#92000f'),(1,'#c4141a')])]: over(o,ramp(v,c),fuda(g))
    over(o,ramp(v,[(0,'#ffd95a'),(1,'#c4760f')]),np.clip(fuda(36)-fuda(40),0,1)*.9)
    t=text('タップではじめる',132,4,3); q=Image.new('L',(w,h),0); q.paste(t,((w-t.width)//2,(h-t.height)//2)); D=gauss(dist(np.asarray(q)>127,20),.8)
    over(o,ramp(v,[(0,'#3a0004'),(1,'#3a0004')]),sm(D,11)); over(o,ramp(v,[(0,'#ffffff'),(.45,'#fff3b8'),(.6,'#ffd95a'),(1,'#fff0a0')]),sm(D,2)); return o
def ribbon():
    w,h=1100,300; o=np.zeros((h,w,4),np.float32); Y,X=np.mgrid[0:h,0:w].astype(np.float32); y0,y1=60,206; arc=lambda x: 14*np.cos((x-w/2)/(w/2)*1.45); v=(Y-y0)/(y1-y0); one=lambda c: ramp(v,[(0,c),(1,c)])
    body=lambda g: gauss(((X>120+g)&(X<w-120-g)&(Y>y0-arc(X)+g)&(Y<y1-arc(X)-g)).astype(np.float32),1.1)                                # 少し反った帯
    def tail(sg,g): x=np.abs(X-w/2); y=Y-34; tip=w/2-24-g-np.maximum(0,46-np.abs(y-(y0+y1)/2)*.9)*.9; return gauss((((X<w/2) if sg>0 else (X>=w/2))&(x>w/2-190)&(x<tip)&(y>y0+g)&(y<y1-g)).astype(np.float32),1.1)
    for sg in(1,-1):
        for g,c in [(0,'#1c0004'),(6,'#e0a030'),(13,'#8c000e')]: over(o,one(c),tail(sg,g))
    for g,c in [(0,[(0,'#1c0004'),(1,'#1c0004')]),(6,[(0,'#fff0a0'),(.5,'#ffc93a'),(1,'#d08a1a')]),(14,[(0,'#f0301f'),(.5,'#cf1018'),(1,'#a00012')])]: over(o,ramp(v,c),body(g))
    q=np.asarray(text('芸人育成ゲーム',104,6,2))>127; a=np.zeros((h,w),bool); hh,ww=q.shape; x0=(w-ww)//2
    for i in range(ww): y=int(round((y0+y1)/2-hh/2-arc(x0+i))); a[y:y+hh,x0+i]=q[:,i]
    D=gauss(dist(a,16),.8); over(o,one('#4a0006'),sm(D,8)); over(o,ramp(v,[(0,'#ffffff'),(1,'#ffeeb0')]),sm(D,1)); return o
def save(o,name,s=2):
    im=Image.fromarray(np.uint8(np.clip(np.dstack([o[...,:3],o[...,3]*255]),0,255)),'RGBA'); im.resize((im.width//s,im.height//s),Image.LANCZOS).save(os.path.join(OUT,name),quality=90,alpha_quality=95,method=6)
def job(k):
    if k=='start': return save(start(),'start.webp')
    if k=='ribbon': return save(ribbon(),'ribbon.webp')
    o,f,e=letters(*((L1,'gold',D1) if k=='1' else (L2,'red',D2))); save(o,f'logo{k}.webp',SS); return f,e
def init(f,o): global FONT,OUT; FONT,OUT=f,o
def main(font,out):
    init(font,out); os.makedirs(out,exist_ok=True)
    with Pool(4,init,(font,out)) as p: (f1,_),(f2,e2),*_=p.map(job,['1','2','start','ribbon'],1)
    a=np.maximum(f1*(1-e2),f2); im=Image.fromarray(np.uint8(np.dstack([np.full(a.shape+(3,),255.),a*255])),'RGBA').resize((W//2,H//2),Image.LANCZOS); im.save(os.path.join(out,'logo_mask.webp'),lossless=True,quality=100,method=6)
    for n in('logo1','logo2','logo_mask','ribbon','start'): print(n+'.webp',Image.open(os.path.join(out,n+'.webp')).size,os.path.getsize(os.path.join(out,n+'.webp'))//1024,'KB')
if __name__=='__main__':
    if len(sys.argv)<2 or not os.path.exists(sys.argv[1]): sys.exit(__doc__)
    main(sys.argv[1],sys.argv[2] if len(sys.argv)>2 else os.path.join(ROOT,'images/title'))
