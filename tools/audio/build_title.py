"""【提案・未承認】タイトル画面(title.html)の音の案を作る。A 祭り囃子 / B 決勝の生中継 / C ファンクブラス。曲は3つとも、このスクリプトに書いた自作。

使い方: python3 tools/audio/build_title.py <素材のフォルダ> <書き出し先>   (素材は build_gacha.py と同じ。要 ffmpeg・fluidsynth・numpy)
書き出すもの: song<案>.mp3 = はじまり(0〜5.35秒)+くり返し1回分。go<案>.mp3 = 札をタップした音。実行すると表示される「くり返し」の秒が、ページ側の loopStart・loopEnd になる。
mp3 の頭には0.15秒の前置きがあり、0.05秒の所に目印の音が入っている(機種による頭のずれを直すため。鳴らさない)。
0秒=せり上がりの動きの始まり。時刻は title.html に合わせてある。動きを変えたら、ここも直して作り直す。
"""
import os
import sys
if len(sys.argv) < 3:
    sys.exit(__doc__)
import importlib.util
sp=importlib.util.spec_from_file_location('bg',os.path.join(os.path.dirname(os.path.abspath(__file__)),'build_gacha.py')); G=importlib.util.module_from_spec(sp); sp.loader.exec_module(G); globals().update({k:v for k,v in vars(G).items() if not k.startswith('__')})
from concurrent.futures import ProcessPoolExecutor
RISE,CUTT,HIRA,TAKE,L1,DON=.25,3.05,3.65,4.05,5.15,5.35      # title.html の時刻(秒)
N={'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}
def key(s): return 12*(int(s[-1])+1)+N[s[0]]+s.count('#')-s[1:-1].count('b')
def tune(txt,bpm,t0=0,v=104,tr=0,leg=.92):
    """'A4:3 r:2'(16分音符で数える)→ 音の並び。拍の頭を少し強く"""
    u=60000/bpm/4; p=0; o=[]
    for bar,line in enumerate(txt.strip().split('|')):
        s=0
        for w in line.split():
            k,l=w.split(':'); l=float(l)
            if k!='r': o.append((t0+p*u,key(k)+tr,v+(8 if p%8==0 else 0),l*u*leg))
            p+=l; s+=l
        assert s==16,(bar+1,s,line)
    return o
CH={'':(0,4,7),'m':(0,3,7),'m7':(0,3,7,10),'7':(0,4,7,10),'s':(0,5,7)}
def chords(txt):
    o=[]
    for w in txt.split():
        r=w[:2] if len(w)>1 and w[1] in'#b' else w[0]; o.append((N[r[0]]+(r[1:]=='#')-(r[1:]=='b'),CH[w[len(r):]]))
    return o
def pad(ch,bpm,lo,v,t0=0,leg=.98):          # 和音をのばす。lo より上で、いちばん低い形
    b=240000/bpm; return [(t0+i*b,lo+(r+x-lo)%12,v,b*leg) for i,(r,c) in enumerate(ch) for x in c]
def line(ch,bpm,lo,pat,t0=0):                 # 低音。pat=[(16分の位置,根音からの半音,強さ,長さ)]
    u=60000/bpm/4; return [(t0+(i*16+p)*u,lo+(r-lo)%12+x,v,l*u) for i,(r,c) in enumerate(ch) for p,x,v,l in pat]
def beat(P,bars,bpm,k,v=110):                 # P='x..X'(1文字=16分)。X=強く
    u=60000/bpm/4; return [((b*16+i)*u,k,{'X':v,'x':v-22,'o':v-42}[c],110) for b in range(bars) for i,c in enumerate(P[b%len(P)] if isinstance(P,list) else P) if c!='.']
def hits(bus,snd,P,bars,bpm,v,t0=0,pan=0):    # 太鼓の音を並べる
    u=60/bpm/4
    for b in range(bars):
        for i,c in enumerate(P[b%len(P)] if isinstance(P,list) else P):
            if c!='.': add(bus,nl(snd,v),t0+(b*16+i)*u,{'X':0,'x':-5,'o':-10}[c],pan)
def riser(T,f0=300,f1=6000,seed=5):           # シュワーッと上がる音
    n=int(T*SR); x=R(seed).randn(n,2); o=np.zeros((n,2)); K=16
    for i in range(K):
        a,b=i/K,(i+1)/K; w=np.clip(1-np.abs(np.arange(n)/n*K-(i+.5)),0,1)[:,None]; f=f0*(f1/f0)**((a+b)/2); o+=eq(x,('hp',f*.7,1.2),('lp',f*1.5,1.2))*w/np.sqrt(f)*20
    return o*(np.linspace(0,1,n)**1.8)[:,None]
def song(bpm,bars,intro,body,extra=1):
    """はじまり(0〜DON)+くり返し。くり返しは、はじめの響きが消えた1小節目の頭から"""
    bar=240/bpm; L=bars*bar; X=new(DON+L+bar+2.5); add(X,intro,0)
    b=body(bar); two=new(L+L/bars*extra+3); add(two,b); add(two,b,L); add(X,two[:int((L+bar+.05)*SR)],DON)
    return X,DON+bar,DON+bar+L
XF=int(.02*SR)
def seam(x,a,b):                              # くり返しの終わりを、始まりの手前の音へなめらかにつなぐ
    i,j=int(round(a*SR)),int(round(b*SR)); w=np.linspace(0,1,XF)[:,None]; y=x[:j].copy(); y[-XF:]=y[-XF:]*np.cos(w*np.pi/2)**2+x[i-XF:i]*np.sin(w*np.pi/2)**2; return y
clap=lambda:nl(dr([(0,39,118,100)],tail=400),-20)

# ---------- A 祭り囃子 ----------
def songA():
    bpm=132; ch=chords('Dm Gm Dm C Bb F Gm Dm F C Dm Am Bb F C Am')
    lead='''A4:2 C5:2 D5:4 F5:2 D5:2 C5:2 D5:2|G5:4 F5:2 D5:2 F5:4 D5:2 C5:2|A4:2 C5:2 D5:4 F5:2 G5:2 A5:4|C6:2 A5:2 G5:2 F5:2 G5:4 A5:4|
D6:4 C6:2 A5:2 C6:4 A5:2 G5:2|A5:4 G5:2 F5:2 G5:4 F5:2 D5:2|F5:2 G5:2 A5:2 F5:2 G5:2 F5:2 D5:2 C5:2|D5:6 D5:2 D5:4 r:4'''
    flute='''A5:8 F5:4 G5:4|A5:4 C6:4 G5:8|F5:6 G5:2 A5:4 D5:4|G5:4 E5:4 C5:8|D5:4 F5:4 A#5:8|A5:6 G5:2 F5:4 G5:4|G5:4 A5:4 C6:4 D6:4|D6:4 C6:4 A5:6 r:2'''
    def body(bar):
        T=bar*16; b=new(T+3); H=bar*8000
        s=tune(lead,bpm,0,112); lay(b,sf(106,s+[(t,k-12,v-14,l) for t,k,v,l in s]),0,-17.5,-.12); lay(b,sf(107,[(t,k,v-10,l) for t,k,v,l in s]),0,-23,.2)
        f=tune(flute,bpm,H,108,12); lay(b,sf(72,f),0,-20,.1); lay(b,sf(77,[(t,k-12,v,l) for t,k,v,l in f]),0,-23,.1)
        u=60000/bpm/4; ar=[(H+(i*16+p)*u,lo+(r+c[q%3]-lo)%12,100,u*1.9) for i,(r,c) in enumerate(ch[8:]) for q,p in enumerate((0,3,6,8,11,14)) for lo in (57,)]; lay(b,sf(106,ar),0,-22,-.2)
        g=tune(lead,bpm,0,96,12)[:0]; lay(b,sf(72,[(t,k+12,96,l) for t,k,v,l in s if t>=bar*4000]),0,-25,.15)
        lay(b,sf(48,pad(ch,bpm,55,74)),0,-29); layf(b,sat(sf(33,line(ch,bpm,34,[(0,0,112,3),(3,0,92,2),(6,0,100,2),(8,0,108,3),(11,7,92,2),(14,12,96,2)])),2.5),0,-21)
        hits(b,taiko(50,118),['X.....x.X.x.....','X.....x.X.x.x...','X.....x.X.x.....','X.....x.X..xX.x.'],16,bpm,-19); hits(b,shime(),['x.oxx.oxx.oxx.ox','x.oxx.oxx.oxxxxx'],16,bpm,-28,pan=.25)
        add(b,nl(taiko(44,124),-15),0); add(b,nl(taiko(44,124),-15),bar*8); lay(b,crash(49,2),0,-23); lay(b,crash(49,2),bar*8,-23)
        lay(b,dr([((i*4+2)*u*1.0,54 if 0 else 81,70,200) for i in range(64)]),0,-34,.3)                      # 鉦のかわりの、チリン
        for q in (0,6,8): add(b,nl(taiko(48,122),-17),bar*7+q*u/1000)
        return verb(b,1.1,-17,tail=0)
    I=new(DON+3); lay(I,hyoshi(),RISE,-21)
    t=.75; g=.42; i=0
    while t<CUTT-.02: q=(t-.75)/(CUTT-.75); add(I,nl(taiko(48 if i%2==0 else 52,118),-18),t,-13+11*q,(-.15 if i%2 else .15)); t+=g; g=max(.062,g*.83); i+=1
    lay(I,env(sf(106,[(j*95,62+(j%4)*0+[0,3,5,3][j%4]+(j//8)*5,84+j,90) for j in range(24)],tail=200),(0,-16),(2.3,0)),.76,-24)
    lay(I,gong(-7),CUTT,-18); lay(I,crash(49,1.8),CUTT,-20); add(I,nl(taiko(43,126),-15),CUTT); k=scale(62,98,[0,3,5,7,10]); lay(I,sf(107,gliss(k[2:],.75,.9,66,112,900),tail=900),CUTT+.03,-20)
    for tt,kk in ((HIRA,42),(TAKE,40)): add(I,nl(taiko(kk,120),-19),tt); lay(I,sf(48,[(0,kk+8,100,1100),(0,kk+14,92,1100)],tail=700),tt,-25)
    lay(I,env(sf(72,[(j*70,[86,87][j%2],96,66) for j in range(14)],tail=200),(0,-18),(.95,0)),4.16,-25)
    add(I,nl(taiko(50,124),-16),L1); lay(I,hyoshi(),L1,-20); lay(I,hyoshi(),DON,-17); add(I,nl(taiko(41,127),-12),DON); lay(I,gong(-10),DON,-17)
    return song(bpm,16,verb(I,1.5,-14,tail=.2),body)

# ---------- B 決勝の生中継 ----------
def songB():
    bpm=126; ch=chords('D A Bm G D A Em A Bm G D A G D Em A')
    m1='''A4:3 D5:3 F#5:2 A5:8|G5:3 F#5:3 E5:2 C#5:4 E5:4|B4:3 D5:3 F#5:2 B5:6 A5:2|G5:4 A5:4 F#5:4 D5:4|A4:3 D5:3 F#5:2 A5:6 B5:2|C#6:4 B5:4 A5:4 E5:4|G5:4 F#5:4 E5:4 D5:4|E5:12 r:4'''
    m2='''F#5:8 D5:4 E5:4|F#5:4 G5:4 D5:8|A5:8 F#5:4 E5:4|A5:4 B5:4 E5:8|B5:6 A5:2 G5:4 F#5:4|A5:6 G5:2 F#5:4 D5:4|E5:4 F#5:4 G5:4 B5:4|A5:4 C#6:4 E6:6 r:2'''
    def body(bar):
        b=new(bar*16+3); H=bar*8000; u=60000/bpm/4
        a=tune(m1,bpm,0,112); lay(b,sf(56,a),0,-20); lay(b,sf(61,a+[(t,k-12,v-10,l) for t,k,v,l in a]),0,-20); lay(b,sf(60,[(t,k-12,v,l) for t,k,v,l in a]),0,-24)
        c=tune(m2,bpm,H,108); lay(b,sf(48,c+[(t,k+12,v-6,l) for t,k,v,l in c]),0,-19); lay(b,sf(60,[(t,k-12,v,l) for t,k,v,l in c]),0,-22,-.15); lay(b,sf(56,[(t,k,v,l) for t,k,v,l in c if t>=bar*12000]),0,-22)
        lay(b,sf(48,pad(ch,bpm,57,84)),0,-26); o=[((i*16+p*2)*u,62-12+(r+cc[[0,2,1,2,0,2,1,2][p]]-50)%12+12*(p in(3,7)),96 if p%2==0 else 78,u*1.5) for i,(r,cc) in enumerate(ch) for p in range(8)]; lay(b,sf(45,o),0,-28,.2); lay(b,sf(48,[(t,k,v,l) for t,k,v,l in o]),0,-26,.15)
        layf(b,sf(43,line(ch,bpm,34,[(0,0,110,3),(4,0,96,3),(8,0,106,3),(12,0,96,3)])),0,-21); lay(b,sf(58,line(ch,bpm,38,[(0,0,96,7),(8,0,90,7)])),0,-28)
        sn=beat(['X.oxx.o.X.oxx.x.','X.oxx.o.X.xxxxxx'],16,bpm,38,104); lay(b,dr(sn,48),0,-25); lay(b,dr(beat('X.......x.......',16,bpm,36,118),48),0,-26)
        for i in range(16): lay(b,timp(38+(ch[i][0]-2)%12-(12 if (ch[i][0]-2)%12>6 else 0)),i*bar,-26)
        for q in (0,8): lay(b,crash(49,2.2),q*bar,-20)
        for q in (4,12): lay(b,crash(57,1.6),q*bar,-24)
        lay(b,env(sf(47,[(j*62,45,92,80) for j in range(15)],tail=300),(0,-14),(.93,0)),bar*16-.95,-25)
        return verb(b,1.7,-14,tail=0)
    I=new(DON+3); lay(I,env(cut(sf(47,[(j*55,38,100,80) for j in range(52)],tail=100),0,2.8),(0,-22),(2.8,0)),RISE,-20); lay(I,snare(2.0,0,-20,0),1.05,-23)
    st=[(0,[50,57]),(700,[50,57,62]),(1400,[52,57,64]),(2100,[54,57,66,69])]; lay(I,env(sf(48,[(t,k,96,760) for t,c in st for k in c],tail=60),(0,-14),(2.8,0)),RISE,-20); lay(I,env(sf(60,[(1400,57,100,700),(2100,62,108,700)],tail=60),(0,-8),(2.8,0)),RISE,-23); lay(I,cut(riser(2.0),0,2.0),1.05,-28)
    lay(I,band([(0,[62,66,69,74],.5,122)],900),CUTT,-17); lay(I,crash(49,2.2),CUTT,-18); lay(I,timp(),CUTT,-22); lay(I,env(crowd(3.2,1),(0,-6),(.5,0),(3.1,-16)),CUTT+.05,-26)
    for tt,kk in ((HIRA,46),(TAKE,45)): lay(I,sf(61,[(0,kk,108,1000),(0,kk+7,100,1000)],tail=500)+sf(58,[(0,kk-12,108,1000)],tail=500),tt,-23); lay(I,timp(kk-12+2),tt,-24)
    lay(I,snare(.75,0,-16,0),4.4,-24); lay(I,timp(45),L1,-20); lay(I,sf(55,[(0,57,112,150)],tail=300),L1,-22); lay(I,sf(55,[(0,62,124,900),(0,50,118,900)],tail=1000),DON,-17); add(I,nl(taiko(43,126),-15),DON)
    return song(bpm,16,verb(I,1.8,-13,tail=.2),body)

# ---------- C ファンクブラス ----------
def songC():
    bpm=128; ch=chords('Em7 Em7 Em7 Em7 Am7 Am7 C D C D Em Em C D Am B7')
    rf='''E5:2 r:1 E5:1 G5:2 r:2 A5:2 G5:2 E5:2 D5:2|E5:2 r:6 r:2 B4:2 D5:2 E5:2|r:2 E5:2 G5:2 r:2 B5:3 A5:3 G5:2|A5:2 G5:2 E5:4 r:8|
A5:2 r:1 A5:1 C6:2 r:2 D6:2 C6:2 A5:2 G5:2|A5:2 r:6 r:2 E5:2 G5:2 A5:2|G5:3 E5:3 G5:2 C6:4 G5:4|A5:3 F#5:3 A5:2 D6:6 r:2'''
    m2='''G5:6 E5:2 G5:4 A5:4|A5:6 F#5:2 A5:4 B5:4|B5:4 D6:2 B5:6 A5:2 G5:2|E5:12 D5:2 E5:2|G5:6 E5:2 G5:4 A5:4|B5:4 A5:4 F#5:4 D5:4|C6:4 B5:2 A5:2 G5:4 A5:4|B5:4 F#5:4 B5:6 r:2'''
    def body(bar):
        b=new(bar*16+3); H=bar*8000; u=60000/bpm/4
        a=tune(rf,bpm,0,114,0,.8); lay(b,sf(61,a+[(t,k-12,v-8,l) for t,k,v,l in a]),0,-18.5); lay(b,sf(56,a),0,-23); lay(b,sf(66,[(t,k-12,v,l) for t,k,v,l in a]),0,-24)
        c=tune(m2,bpm,H,112); lay(b,sf(65,c),0,-19.5); lay(b,sf(56,[(t,k,v-8,l) for t,k,v,l in c]),0,-23); st=[(H+(i*16+p)*u,60+(r+x-60)%12,112,u*1.4) for i,(r,cc) in enumerate(ch[8:]) for p in (6,14) for x in cc]; lay(b,sf(61,st),0,-22,.15)
        gt=[((i*16+p)*u+q*4,52+(r+x-52)%12,104 if p%4==2 else 82,u*.8) for i,(r,cc) in enumerate(ch) for p in (2,3,6,7,10,11,14,15) for q,x in enumerate(cc)]; lay(b,sf(28,gt),0,-26,-.35); lay(b,sf(16,pad(ch,bpm,57,78)),0,-29,.3)
        layf(b,sat(sf(36,line(ch,bpm,28,[(0,0,118,2.6),(3,0,96,1),(4,12,108,1.5),(6,0,104,1.6),(8,0,112,1.6),(10,10,96,1.4),(11,12,104,1.4),(14,7,100,1.8)])),2.5),0,-19.5)
        lay(b,dr(beat(['X..x....x.X.....','X..x....x.X..x..'],16,bpm,36,120)),0,-23); lay(b,dr(beat(['....X.......X...']*3+['....X..o.o..X.xx'],16,bpm,38,120)),0,-21); lay(b,dr(beat('x.x.x.x.x.x.x.x.',16,bpm,42,96)+beat('..............x.',16,bpm,46,90)),0,-29,.2); lay(b,dr(beat('....X.......X...',16,bpm,39,110)),0,-26); lay(b,dr(beat('xoxoxoxoxoxoxoxo',16,bpm,54,90)),0,-32,-.3)
        for q in (0,8): lay(b,crash(49,2),q*bar,-21)
        lay(b,crash(57,1.4),4*bar,-25); return verb(b,.8,-18,tail=0)
    I=new(DON+3); u=60/bpm; k=0; t=CUTT-6*u
    while t<CUTT-.01: lay(I,dr([(0,36,118,150)]),t,-24+k*.8); lay(I,dr([(0,39,100,100)],tail=300),t+u/2,-31+k); t+=u; k+=1
    lay(I,riser(2.75),RISE+.05,-23); lay(I,snare(4*u,0,-18,0,u/4),CUTT-4*u,-23); lay(I,env(sf(36,[(j*u*500,28+(12 if j%2 else 0),100,u*420) for j in range(12)],tail=100),(0,-12),(2.8,0)),CUTT-6*u,-24)
    lay(I,band([(0,[64,67,71,76],.35,122)],700),CUTT,-17); lay(I,crash(49,2),CUTT,-18); lay(I,env(crowd(3.2,1),(0,-4),(.4,0),(3.1,-16)),CUTT+.05,-24)
    for tt,kk in ((HIRA,40),(TAKE,39)): lay(I,sf(61,[(0,kk+12,110,900),(0,kk+18,100,900)],tail=400),tt,-24); layf(I,sat(sf(38,[(0,kk-12,116,1000)],tail=300),3),tt,-20)
    f=[(j*u*250,[50,50,48,48,47,45,43,41][j] if j<8 else 41,100+j*3,100) for j in range(7)]; lay(I,dr(f),4.45,-22); lay(I,dr([(0,38,124,100)]),L1,-21); lay(I,sf(55,[(0,64,124,700),(0,52,118,700)],tail=900),DON,-17); add(I,nl(taiko(44,124),-17),DON)
    return song(bpm,16,verb(I,1.0,-15,tail=.2),body)

# ---------- はじめる(札をタップした音) ----------
def goA(): b=new(1.4); lay(b,hyoshi(),0,-17); lay(b,hyoshi(),.13,-15); add(b,nl(taiko(46,124),-14),.13); return cut(verb(b,1.0,-13,tail=.1),0,1.4,.0005,.6)
def goB(): b=new(1.6); lay(b,band([(0,[62,66,69,74],.09,112),(.13,[66,69,74,78],.7,124)],700),0,-16); lay(b,crash(49,1.3),.13,-20); lay(b,timp(),.13,-23); return cut(verb(b,1.2,-13,tail=.1),0,1.6,.0005,.6)
def goC(): b=new(1.3); lay(b,band([(0,[64,67,71,74],.08,118),(.13,[64,67,71,76],.35,124)],500),0,-16); lay(b,dr([(0,38,120,100),(130,38,124,100),(130,36,124,100)]),0,-20); lay(b,crash(49,1),.13,-21); return cut(verb(b,.8,-15,tail=.1),0,1.3,.0005,.5)

LEAD,MARK=.15,.05
def lufs(x):
    import re; r=subprocess.run(['ffmpeg','-hide_banner','-f','f64le','-ar',str(SR),'-ac','2','-i','-','-af','ebur128','-f','null','-'],input=x.tobytes(),capture_output=True); return float(re.findall(rb'I:\s+(-?[\d.]+) LUFS',r.stderr)[-1])
def enc(n,x,rate='128k'):
    y=new(LEAD); y[int(MARK*SR):int(MARK*SR)+20]=.5; y=np.vstack([y,x]); assert np.abs(y).max()<1,n
    subprocess.run(['ffmpeg','-v','error','-y','-f','f64le','-ar',str(SR),'-ac','2','-i','-','-c:a','libmp3lame','-b:a',rate,'-map_metadata','-1',OUT+n+'.mp3'],input=y.tobytes(),check=True)
def work(n):
    if n[0]=='g': x=np.clip(limit(nl(globals()['go'+n[-1]](),-14)),-1,1); enc(n,x); return f'{n} {sec(x):.2f}秒 {loud(x):.1f}'
    x,a,b=globals()['song'+n[-1]](); g=-17-lufs(x[int(a*SR):int(b*SR)].copy()); x=x*db(g); x=limit(x,-1.5); x=seam(x,a,b); x=np.vstack([x,x[int(round(a*SR)):int(round(a*SR))+int(.15*SR)]]); enc(n,np.clip(x,-1,1))
    return f'{n} くり返し {a:.4f}〜{b:.4f}秒 くり返しの大きさ {lufs(x[int(a*SR):int(b*SR)].copy()):.1f} はじまり {lufs(x[:int(DON*SR)].copy()):.1f} 最大 {20*np.log10(np.abs(x).max()):.1f} {os.path.getsize(OUT+n+".mp3")//1024}KB'
if __name__=='__main__':
    with ProcessPoolExecutor(3) as ex:
        for r in ex.map(work,os.environ.get('W','songA songB songC goA goB goC').split()): print(r,flush=True)
