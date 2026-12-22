"""ネタ作り(ガチャ)の演出の音を作る。どの場面でどの音を鳴らすかは 03_NETA §3.2(2026-12-22 ユーザー決定)、出典とライセンスは audio/CREDITS.md。

使い方: python3 -I tools/audio/build_gacha.py <素材のフォルダ> [書き出し先]   (要 ffmpeg・fluidsynth・numpy。書き出し先を省くと audio/gacha/)
書き出すもの: <場面>.mp3。実行すると表示される「鳴り始め」の秒を、js/gacha-sound.js の HEAD に写す(機種によって mp3 の頭がずれるのを、これで直す)。
素材のフォルダに置くもの(楽器を鳴らした途中の音も、この中の _tmp/ にためる):
  sfx-kit/                     git clone https://github.com/wyzowl/sfx-kit
  FluidR3_GM.sf2               Debian・Ubuntu の fluid-soundfont-gm に入っている
  bdrum_fff_1.wav              https://github.com/sgossner/VSCO-2-CE の VSCO 1 Percussion/drums/bass/
  Claves1_Hit_v2_rr1_Mid.wav   https://github.com/sgossner/VCSL の Idiophones/Struck Idiophones/Claves/
場面の時刻は js/gacha.js に合わせてある(秒)。演出の長さを変えたら、ここも直して作り直す。
"""
import functools
import hashlib
import json
import os
import struct
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

if len(sys.argv) < 2:
    sys.exit(__doc__)
SR = 44100
SRC = os.path.join(sys.argv[1], '')
OUT = os.path.join(sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'audio', 'gacha'), '')
SF2, TMP = SRC + 'FluidR3_GM.sf2', SRC + '_tmp/'
for d in (TMP, OUT):
    os.makedirs(d, exist_ok=True)

# ========== 道具: 素材を読む・楽器を鳴らす・切る・重ねる・響かせる・大きさをそろえる ==========
db=lambda v:10**(v/20)
sec=lambda x:len(x)/SR
def rd(p):
    o=subprocess.run(['ffmpeg','-v','error','-i',p,'-ac','2','-ar',str(SR),'-f','f32le','-'],capture_output=True); assert not o.stderr,o.stderr
    return np.frombuffer(o.stdout,np.float32).reshape(-1,2).astype(np.float64)
def vlq(n):
    b=[n&127]; n>>=7
    while n: b.append(n&127|128); n>>=7
    return bytes(b[::-1])
def sf(prog,notes,bank=0,tail=1500,drum=False,ev=()):
    """楽器の音。notes=[(ミリ秒,音の高さ,強さ,長さミリ秒)]。ev=[(ミリ秒,MIDIの命令)]。頭が0ミリ秒"""
    c=9 if drum else 0; E=[(0,0,bytes([0xB0|c,0,bank])),(0,1,bytes([0xC0|c,prog]))]
    for t,k,v,l in notes: E+=[(int(t),3,bytes([0x90|c,int(k),max(1,min(127,int(v)))])),(int(t+l),2,bytes([0x80|c,int(k),0]))]
    E+=[(int(t),2,bytes([m[0]|c])+bytes(m[1:])) for t,m in ev]; E.sort(key=lambda e:e[:2])
    d=b'\x00\xff\x51\x03'+(1000000).to_bytes(3,'big'); t=0
    for a,_,m in E: d+=vlq(a-t)+m; t=a
    d+=vlq(tail)+b'\xff\x2f\x00'; mid=b'MThd'+struct.pack('>IHHH',6,0,1,1000)+b'MTrk'+struct.pack('>I',len(d))+d
    h=TMP+hashlib.md5(mid).hexdigest()
    if not os.path.exists(h+'.wav'):
        w=f'{h}.{os.getpid()}.tmp.wav'; open(h+'.mid','wb').write(mid); r=subprocess.run(['fluidsynth','-ni','-q','-g','0.5','-R','0','-C','0','-r',str(SR),'-O','s24','-F',w,SF2,h+'.mid'],capture_output=True,text=True)
        assert os.path.exists(w),r.stderr; os.replace(w,h+'.wav')
    x=rd(h+'.wav')[:int((t+tail)*SR/1000)]; n=min(len(x),int(.12*SR)); x[len(x)-n:]*=np.linspace(1,0,n)[:,None]; return x   # 終わりは必ず静かに消す
dr=lambda notes,kit=0,tail=1500: sf(kit,notes,drum=True,tail=tail)
bend=lambda v:(0xE0,int(8192+v*8191)&127,int(8192+v*8191)>>7)   # -1〜1(ふつうは上下2半音)
def new(s): return np.zeros((int(s*SR),2))
def add(bus,x,t=0,g=0,pan=0,w=1):
    """busのt秒の所へ重ねる。g=デシベル pan=-1〜1 w=広がり"""
    m=x.mean(1,keepdims=True); x=(m+(x-m)*w)*db(g)*np.array([min(1,1-pan),min(1,1+pan)]); i=int(round(t*SR)); a=max(0,-i); n=min(len(x)-a,len(bus)-max(0,i))
    if n>0: bus[max(0,i):max(0,i)+n]+=x[a:a+n]
    return bus
def cut(x,a=0,b=None,fi=.002,fo=.01):
    x=x[int(a*SR):None if b is None else int(b*SR)].copy(); i=min(len(x),max(1,int(fi*SR))); o=min(len(x),max(1,int(fo*SR)))
    x[:i]*=np.linspace(0,1,i)[:,None]; x[-o:]*=np.linspace(1,0,o)[:,None]**1.5; return x
def env(x,*p):
    """音量の動き。p=(秒,デシベル)の並び"""
    t=np.arange(len(x))/SR; return x*db(np.interp(t,[a for a,_ in p],[b for _,b in p]))[:,None]
def fft(x,H,pad=.3):
    n=len(x)+int(pad*SR); N=1<<int(np.ceil(np.log2(n))); w=2*np.pi*np.fft.rfftfreq(N); return np.fft.irfft(np.fft.rfft(x,N,axis=0)*H(w)[:,None],N,axis=0)[:len(x)]
def bq(kind,f,q=.707,g=0):
    w=2*np.pi*f/SR; c,s=np.cos(w),np.sin(w); a=s/(2*q); A=10**(g/40)
    if kind=='hp': b0,b1,b2,a0,a1,a2=(1+c)/2,-(1+c),(1+c)/2,1+a,-2*c,1-a
    elif kind=='lp': b0,b1,b2,a0,a1,a2=(1-c)/2,1-c,(1-c)/2,1+a,-2*c,1-a
    elif kind in('hs','ls'):
        r=2*np.sqrt(A)*a; k=1 if kind=='hs' else -1
        b0,b1,b2=A*((A+1)+k*(A-1)*c+r),-2*k*A*((A-1)+k*(A+1)*c),A*((A+1)+k*(A-1)*c-r); a0,a1,a2=(A+1)-k*(A-1)*c+r,2*k*((A-1)-k*(A+1)*c),(A+1)-k*(A-1)*c-r
    return lambda W:(b0+b1*np.exp(-1j*W)+b2*np.exp(-2j*W))/(a0+a1*np.exp(-1j*W)+a2*np.exp(-2j*W))
def eq(x,*f):
    """f=('hp',周波数)('lp',周波数)('hs',周波数,Q,デシベル)('ls',周波数,Q,デシベル)"""
    def H(w):
        h=1
        for k in f: h=h*bq(*k)(w)
        return h
    return fft(x,H)
def sat(x,d=2):                              # ひずませて倍音を足す(低い音をスマホでも聞こえるようにする)
    p=np.abs(x).max()+1e-9; return np.tanh(x/p*d)/np.tanh(d)*p
def pitch(x,s):                              # 速さごと高さを変える(半音)
    r=2**(s/12)
    if r>1: x=fft(x,lambda w:1/(1+(w/(np.pi/r*.92))**16))
    p=np.arange(0,len(x)-3,r); i=p.astype(int); f=(p-i)[:,None]; g=lambda k:x[np.clip(i+k,0,len(x)-1)]; a,b,c,d=g(-1),g(0),g(1),g(2)
    return b+.5*f*(c-a+f*(2*a-5*b+4*c-d+f*(3*(b-c)+d-a)))
_ir={}
def ir(rt,lp=7000,seed=3):
    k=(rt,lp,seed)
    if k not in _ir:
        n=int(rt*1.3*SR); r=np.random.RandomState(seed); t=np.arange(n)/SR; h=r.randn(n,2)*(10**(-3*t/rt))[:,None]; h2=fft(h,lambda w:1/np.sqrt(1+(w*SR/2/np.pi/lp)**4)); d=fft(h,lambda w:1/np.sqrt(1+(w*SR/2/np.pi/(lp/4))**4)); m=np.clip(t/rt*1.4,0,1)[:,None]; h=h2*(1-m)+d*m
        h[:int(.004*SR)]*=np.linspace(0,1,int(.004*SR))[:,None]; _ir[k]=h/np.sqrt((h**2).sum(0))
    return _ir[k]
def verb(x,rt=1.2,wet=-12,pre=.012,lp=7000,tail=None,hp=180):
    """響き。wet=響きの大きさ(デシベル) tail=後ろに足す秒"""
    t=rt if tail is None else tail; y=np.vstack([x,np.zeros((int(t*SR),2))]); h=ir(rt,lp); N=1<<int(np.ceil(np.log2(len(y)+len(h)))); z=np.fft.irfft(np.fft.rfft(eq(y,('hp',hp)),N,axis=0)*np.fft.rfft(h,N,axis=0),N,axis=0)[:len(y)]
    p=int(pre*SR); z=np.vstack([np.zeros((p,2)),z])[:len(y)]; return y+z*db(wet)
phone=lambda x:eq(x,('hp',420,.8),('hp',240,.7),('lp',12000))     # スマホの小さなスピーカーで鳴る分だけ
kw=lambda x:eq(x,('hp',38,.5),('hs',1500,.707,4))                 # 耳の感じ方に近い重み
def win(x,w=.1):
    k=int(w*SR); c=np.vstack([np.zeros((1,2)),np.cumsum(x**2,0)]); n=max(1,len(x)-k); i=np.arange(0,n,max(1,k//8)); j=np.minimum(i+k,len(x)); return 10*np.log10(((c[j]-c[i])/k).sum(1)+1e-12)
loud=lambda x,w=.1:win(kw(phone(x)),w).max()
def limit(x,top=-1.5,w=.004):
    k=int(w*SR)|1; a=np.abs(x).max(1); p=np.pad(a,(k,k)); m=np.lib.stride_tricks.sliding_window_view(p,2*k+1).max(1); g=np.minimum(1,db(top)/np.maximum(m,1e-9)); g=np.convolve(np.pad(g,(k//2,k//2),'edge'),np.ones(k)/k,'valid'); return x*g[:,None]

# ========== 素材と楽器 ==========
# SFX=SFX Kit by Wyzowl  VSC=VSCO 2 CE・VCSL  sf・dr=FluidR3 GM(楽器)。ほかは計算
KIT = {s['id']: s for s in json.load(open(SRC + 'sfx-kit/sounds.json', encoding='utf-8'))['sounds']}
SFX = functools.lru_cache(None)(lambda n: rd(SRC + 'sfx-kit/' + KIT[n]['file']))
VSC = functools.lru_cache(None)(lambda n: rd(SRC + n + '.wav'))
nl=lambda x,v:x*db(v-loud(x))                # スマホで聞こえる大きさを v にする
nf=lambda x,v:x*db(v-win(kw(x)).max())       # 全体の大きさを v にする(低い音用)
def plus(*a):                                 # 長さのちがう音を足す。a=(音,デシベル)
    y=np.zeros((max(len(x) for x,_ in a),2))
    for x,g in a: y[:len(x)]+=x*db(g)
    return y
def lay(bus,x,t=0,v=-20,pan=0,w=1): return add(bus,nl(x,v),t,0,pan,w)
def layf(bus,x,t=0,v=-20,pan=0,w=1): return add(bus,nf(x,v),t,0,pan,w)
R=np.random.RandomState
PENTA=[0,2,4,7,9]
def scale(lo,hi,steps,root=62): return [k for k in range(lo,hi+1) if (k-root)%12 in steps]
def gliss(ks,T,pw=.85,v0=55,v1=110,ln=500,t0=0): n=len(ks); return [(t0+T*1000*(i/max(1,n-1))**pw,k,v0+(v1-v0)*i/n,ln) for i,k in enumerate(ks)]
RUN=[74,76,78,81,83,86,88,90,93,95]           # 10枚の音: レから上がっていくレミファ#ラシ
KNOCK=[0,.05]+[.3,.4,.5,.6]+[.7+.05*i for i in range(8)]; KAMP=[.45,.3]+[min(1,.3+n*.07) for n in range(12)]   # ガタガタの時刻(場面の400ミリ秒が0)
@functools.lru_cache(None)
def taiko(k=48,v=110,big=1):
    """大きな太鼓: 皮の当たる音と、胴の低い音を重ねる(低い音だけだとスマホで聞こえない)"""
    b=new(1.6); add(b,nf(sf(116,[(0,k,v,900)],tail=1200),-14)); add(b,nf(cut(pitch(VSC('bdrum_fff_1'),(k-46)*.6),.078,1.3,.001,.4),-15 if big else -20)); s=sat(b,3.2); add(s,nl(eq(sf(117,[(0,k+4,v,500)],tail=700),('hp',150)),-25)); add(s,nl(cut(dr([(0,28,v,200)]),0,.09,.001,.05),-31)); return env(s,(0,0),(.5,-3),(1.5,-20))
@functools.lru_cache(None)
def shime(v=110,p=0):
    """小さく高い太鼓(テン)"""
    b=new(.5); add(b,nl(pitch(dr([(0,61,v,300)],tail=500),5+p),-20)); add(b,nl(pitch(dr([(0,65,v,300)],tail=500),2+p),-26)); return cut(b,0,.4,.001,.2)
def hyoshi(v=110):
    """拍子木(チョン): 2本がわずかにずれて当たる"""
    b=new(.4); add(b,nl(pitch(VSC('Claves1_Hit_v2_rr1_Mid')[int(.0085*SR):],-3)[:int(.35*SR)],-20)); add(b,nl(pitch(dr([(0,75,v,200)],tail=400),-5),-23),.007); return b
def moku(v=1,f=395):
    """木魚(ポク)"""
    n=int(.26*SR); u=np.arange(n)/SR; y=np.sin(2*np.pi*np.cumsum(f*(1+.16*np.exp(-u/.012)))/SR)*np.exp(-u/.042)+.35*np.sin(2*np.pi*f*2.42*u)*np.exp(-u/.016); y=np.repeat(y[:,None],2,1); b=new(.3); add(b,nl(y,-20)); add(b,nl(cut(pitch(dr([(0,77,100,100)],tail=300),-6),0,.12),-25)); return b*v
@functools.lru_cache(None)
def gong(s=-9): return cut(pitch(dr([(0,52,120,2500)],tail=3000),s),0,3,.001,.8)
def roll(T,hit,t0,dt0,dt1,v0,v1,seed=1):
    """連打。hit(強さ,何打目)→音。間隔は dt0→dt1、大きさは v0→v1(デシベル)"""
    b=new(T+.6); t=t0; i=0; r=R(seed)
    while t<T-.004:
        q=(t-t0)/(T-t0); add(b,hit(i),t+r.uniform(-.002,.002),v0+(v1-v0)*q+r.uniform(-1,1)-(1.2 if i%2 else 0),pan=(-.18 if i%2 else .18)); t+=dt0+(dt1-dt0)*q; i+=1
    return b
def snare(T,t0=0,v0=-14,v1=0,dt=.031): S=[cut(dr([(0,k,v,150)],48,400),0,.3) for k,v in ((38,112),(40,104),(38,98))]; return roll(T,lambda i:S[i%3],t0,dt,dt,v0,v1)
def ends(b,T,f=.012): return cut(b,0,T,.001,f)
def band(P,tail=1000):
    """P=[(秒,和音の音,長さ,強さ)]。いちばん上の音をトランペットでなぞる"""
    f=lambda ks,d=0:[(t*1000,k+d,v,l*1000) for t,c,l,v in P for k in ks(c)]
    y=nl(sf(61,f(lambda c:c),tail=tail),-20); y=y+nl(sf(57,f(lambda c:c[:2],-12),tail=tail),-25)+nl(sf(48,f(lambda c:c,12),tail=tail),-26)
    return y+nl(sf(56,f(lambda c:c[-1:]),tail=tail),-22)
Dm,Gm,Am=[62,66,69,74],[62,67,71,79],[64,69,73,76]; DHI=[66,69,74,81]
crowd=lambda T,f=.8:cut(plus((nl(SFX('celebration-applause-big'),-20),0),(nl(sf(126,[(0,60,110,4000),(140,67,100,4000)],tail=500),-20),-3)),0,T,.02,f)   # 大勢の拍手(パチパチの粒+奥のざわめき)
crash=lambda k=49,s=1.5,kit=0,v=118:cut(dr([(0,k,v,int(s*1000))],kit,int(s*1000)),0,s,.0008,s*.6)
timp=lambda k=38,v=118:sf(47,[(0,k,v,900)],tail=900)

# ========== 場面ごとの音 ==========
# 考える(0〜0.7秒): 木魚のポクポク
def think():
    b=new(.9)
    for i in range(4): add(b,moku(1,395 if i<3 else 372),i*.205,-i*.6)
    return verb(b,.35,-16,tail=.1)

# ガタガタ(0.4〜2.0秒。ズドンでぴたっと止まる): 太鼓のドロドロ
def gata():
    b=new(1.6); T=[(t,a) for t,a in zip(KNOCK,KAMP)]+[(1.1+.05*i,1.05+.03*i) for i in range(10)]
    for i,(t,a) in enumerate(T): add(b,nl(taiko(55 if i%2 else 52,112,0),-20),t,20*np.log10(a)-1,pan=(-.15 if i%2 else .15)); i>1 and i%2==0 and add(b,nl(shime(),-29),t,20*np.log10(a))
    return ends(b,1.6)

# ズドン・ひらめき(2.0秒): ジャン!+ピコーン
def don():
    b=new(2.0); lay(b,sf(55,[(0,62,118,500),(0,50,110,500)],tail=800),0,-16); layf(b,sat(sf(116,[(0,48,120,600)],8,900),2.5),0,-15); lay(b,cut(dr([(0,49,118,1500)],tail=1500),0,1.5,.001,.7),0,-19); lay(b,dr([(0,38,120,200)],16,500),0,-20); lay(b,sf(11,[(70,81,118,90),(165,86,122,900)],tail=700)+sf(9,[(70,93,90,90),(165,98,100,900)],tail=700)*.6,0,-19); return cut(verb(b,1.1,-14,tail=.1),0,2.0,.0005,.9)

# 光が広がる(2.65秒から。まっ白になる1.4秒後が山、そのあと1回のカードが着くまで残る): 琴+鈴
def glow():
    k=scale(62,98,PENTA); b=new(2.9); lay(b,sf(107,gliss(k[:11],.62,.9,60,96,900)+gliss(k[4:],.72,.85,70,118,1100,680)+gliss(k[6:],.8,.9,58,84,900,1460),tail=900),0,-20); s=cut(dr([(0,83,110,300)],tail=500),0,.3,.001,.15)
    for i in range(23): add(b,nl(s,-30),.05+i*.1,(i*.75-2) if i<14 else 8-(i-14)*.8)
    return cut(verb(b,1.2,-14,tail=.1),0,2.8,.003,.5)

# 10回: 1枚ずつ着く音(0.65秒の切れはしを11個つなげた1本。0.15秒の所で着く。11個目は威力7・8の札に足すきらめき): シュッ+ベル
SL,LD=.65,.15
def swish(b,v): x=SFX('whoosh-fast-soft'); return lay(b,x,LD-KIT['whoosh-fast-soft']['sync']['at']-.02,v)
def ring(i):
    b=new(SL)
    if i==10: lay(b,pitch(SFX('shimmer-short-sparkle'),2),LD,-19); return lay(b,sf(9,[(0,98,100,300),(45,105,100,400)],tail=300),LD,-21)
    k=RUN[i]; swish(b,-30); lay(b,pitch(SFX('foley-card-touch'),-2),LD,-29); return lay(b,sf(8,[(0,k,112,350)],tail=250)+sf(9,[(0,k,80,350)],tail=250)*.35+sf(46,[(0,k-12,90,350)],tail=250)*.6,LD,-20)
def deal():
    b=new(SL*11)
    for i in range(11): add(b,cut(ring(i),0,SL-.01,.001,.08),i*SL)
    return b

# パーツ入手!(威力6まで。0秒=カードが着いた時、0.42秒=「パーツ入手!」の文字が出る時): タタタターン
def res():
    b=new(1.9); t=[0,.14,.28]; lay(b,band([(x,Am,.09,100) for x in t]+[(.42,Dm,.75,118)],800),0,-17); [lay(b,dr([(0,38,112,100)],48,300),x,-24) for x in t]; lay(b,crash(49,1.3),.42,-21); lay(b,timp(),.42,-26); return cut(verb(b,1.0,-14,tail=.3),0,1.9,.0005,.5)

# レア!(威力7・8): ファンファーレ+拍手
def rare():
    b=new(3.2); P=[(0,Am,.09,104),(.14,Am,.09,104),(.28,Am,.09,108),(.42,Dm,.32,120),(.84,Gm,.09,108),(.98,Gm,.09,108),(1.12,Am,.09,112),(1.26,DHI,1.1,124)]; lay(b,band(P,900),0,-16.5)
    for t in (0,.14,.28,.84,.98,1.12): lay(b,dr([(0,38,112,100)],48,300),t,-24)
    lay(b,crash(49,.8),.42,-22); lay(b,crash(49,1.8),1.26,-20); lay(b,timp(),1.26,-24); lay(b,env(cut(SFX('celebration-applause-big'),.15,2.85,.02,.8),(0,-9),(.84,-1),(1.8,0),(2.7,-14)),.42,-22); return cut(verb(b,1.2,-14,tail=.2),0,3.2,.0005,.8)

# 威力9: 大きなガタガタ(1.9〜2.8秒。50ミリ秒ごとに揺れ、まっ暗でぴたっと止まる): 太鼓の乱れ打ち
def quake(b,v,x):
    x=x if isinstance(x,list) else [x]; [add(b,nl(x[i*5%len(x)],v),i*.05,-9+i*.53,pan=(-.3 if i%2 else .3)) for i in range(18)]; return b
def gata9():
    b=new(.9); quake(b,-16,taiko(50,122)); quake(b,-22,shime()); quake(b,-24,cut(hyoshi(),0,.1,.0005,.05)); lay(b,env(sf(106,[(i*50,62+(i//6)*2,100+i,60) for i in range(18)],tail=200),(0,-8),(.9,0)),0,-19); return ends(b,.9,.006)

# 威力9: まっ暗(2.8秒から0.5秒。0.35秒の所で小さく光る。10回の途中の暗転でも鳴る): 心臓のドクン
def dark():
    b=new(1.1)
    for t,f,v in ((.04,62,-17),(.21,54,-19)):
        n=int(.2*SR); u=np.arange(n)/SR; y=np.sin(2*np.pi*np.cumsum(f*(1+1.6*np.exp(-u/.018)))/SR)*np.exp(-u/.055)*np.clip(u/.004,0,1); layf(b,sat(np.repeat(y[:,None],2,1),6),t,v)
    lay(b,dr([(0,81,100,500)],tail=500),.35,-27); return cut(verb(b,.8,-18,tail=.1),0,1.05,.001,.5)

# 威力9: 虹色のズドン(3.3秒。0.13秒後に2つ目の輪): 大太鼓+銅鑼
def don9():
    b=new(2.6); add(b,nl(taiko(45,124),-15)); add(b,nl(taiko(41,127),-13),.13); lay(b,gong(-11),.13,-16); lay(b,hyoshi(),0,-19); lay(b,hyoshi(),.13,-18); return cut(verb(b,1.8,-12,tail=.5),0,2.9,.0005,1.2)

# 威力9: 虹色の光(3.7〜5.5秒。1.8秒後が山): 琴+笛+太鼓
def glow9():
    b=new(2.4); k=scale(62,100,PENTA); n=[]
    for i in range(4): n+=gliss(k[i*2:i*2+10],.42,.9,64+i*8,98+i*9,900,i*450)
    lay(b,sf(107,n,tail=1200),0,-18); lay(b,roll(1.8,lambda i:taiko(52,112,0),0,.09,.05,-13,0),0,-20); s=cut(dr([(0,83,110,300)],tail=500),0,.3,.001,.15); [add(b,nl(s,-30),i*.1,i*.4) for i in range(18)]; f=[(i*75,[81,83][i%2],96+i,72) for i in range(24)]; lay(b,env(sf(72,f,tail=500),(0,-14),(1.8,0)),0,-23); return cut(verb(b,1.4,-13,tail=.2),0,2.5,.003,.7)

# 威力9: 光の柱からカードが降りてくる(1.3秒。1.3秒の所で着地): 笛のヒュ〜+ドロドロ
RNG=[(0,(0xB0,101,0)),(0,(0xB0,100,0)),(0,(0xB0,6,12))]   # 音の高さを1オクターブまで曲げられるようにする
slide=lambda prog,k,T,to,v=110,b=0:sf(prog,[(1,k,v,T*1000)],b,300,ev=RNG+[(1+T*1000*i/60,bend(to/12*(i/60)**1.3)) for i in range(61)])
def god():
    b=new(1.3); lay(b,slide(77,93,1.25,-12),.02,-18); lay(b,roll(1.3,lambda i:taiko(50,112),0,.1,.05,-13,0),0,-20); s=cut(dr([(0,83,110,300)],tail=500),0,.3,.001,.15); [add(b,nl(s,-29),i*.1) for i in range(13)]; return ends(verb(b,1.0,-14,tail=0),1.3,.008)

# 激レア!!(0秒=着地、0.62秒=結果の画面): ファンファーレ+クラッカーと拍手
TUT=[(0,Dm,.24,120),(.31,Dm,.1,108),(.465,Dm,.1,112),(.62,Gm,.27,120),(.93,[64,69,73,81],.27,122),(1.24,[66,69,74,81,86],1.75,126)]
def hit9():
    b=new(4); lay(b,band(TUT,1200),0,-14); lay(b,sf(55,[(0,62,124,500),(1240,62,124,900)],tail=900),0,-19); lay(b,crash(49,1.4),0,-17); lay(b,crash(49,2.4),1.24,-17); lay(b,snare(1.24,.62,-10,0),0,-22); [lay(b,timp(k),t,-24) for t,k in ((0,38),(.62,43),(.93,45),(1.24,38))]; lay(b,SFX('celebration-popper'),0,-18); lay(b,SFX('celebration-popper'),.13,-21,.4); lay(b,env(crowd(4,1),(0,-14),(1.3,-1),(2.6,0),(4,-14)),.1,-18.5); return cut(verb(b,1.4,-14,tail=.2),0,4.1,.0005,1.2)

# ========== 書き出し: 場面ごとに、スマホの小さなスピーカーで聞こえる大きさをそろえる ==========
CUE = dict(think=(think, -28), gata=(gata, -21), don=(don, -14), glow=(glow, -21), deal=(deal, -20.5), res=(res, -17), rare=(rare, -15.5),
           gata9=(gata9, -16.5), dark=(dark, -20), don9=(don9, -12.5), glow9=(glow9, -18.5), god=(god, -18.5), hit9=(hit9, -13))   # 作り方, 聞こえる大きさ(デシベル)


def write(n):
    fn, v = CUE[n]
    x = nl(fn(), v)
    for _ in range(8):                      # 低い音ばかりで、スマホで聞こえる分が足りないものは、低い音を少しずつ減らす
        if win(kw(x)).max() <= v + 6: break
        x = nl(eq(x, ('ls', 150, .7, -2.5)), v)
    y = np.clip(limit(x, -1.5), -1, 1)
    run = lambda *a, **k: subprocess.run(['ffmpeg', '-v', 'error', '-y', *a], check=True, **k)
    run('-f', 'f64le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_s16le', f'{TMP}{n}.wav', input=y.tobytes())
    run('-i', f'{TMP}{n}.wav', '-c:a', 'libmp3lame', '-b:a', '128k', '-map_metadata', '-1', f'{OUT}{n}.mp3')
    a = np.abs(y).max(1)
    return f'{n:6} 長さ {sec(y):.2f}秒  鳴り始め {np.argmax(a > a.max() * .03) / SR:.4f}  スマホでの大きさ {loud(y):.1f}'


if __name__ == '__main__':
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(write, CUE): print(r, flush=True)
