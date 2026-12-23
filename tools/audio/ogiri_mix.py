# 大喜利ライブの音量を測る(2/2): ogiri_mix.js の WAV を、BGMとの差(dB)で並べる。フォルダを2つ渡すと前後を比べる
# 聞こえの補正は ITU-R BS.1770。BGMは平均、ほかは0.2秒の最大。「スマホ想定」は500Hzより下を落とした値
import sys,wave,glob,os
import numpy as np
def rd(f):
    w=wave.open(f);return np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2)/32768
def bq(b,a,x):
    n=len(x)+48000;w=np.exp(-1j*2*np.pi*np.arange(n//2+1)/n);H=(b[0]+b[1]*w+b[2]*w*w)/(a[0]+a[1]*w+a[2]*w*w)
    return np.fft.irfft(np.fft.rfft(x,n)*H,n)[:len(x)]
def K(x):
    x=bq([1.53512485958697,-2.69169618940638,1.19839281085285],[1,-1.69065929318241,.73248077421585],x)
    return bq([1,-2,1],[1,-1.99004745483398,.99007225036621],x)
def hp(x,f=500):
    w=2*np.pi*f/48000;al=np.sin(w)/2/.7071;c=np.cos(w);a0=1+al
    return bq([(1+c)/2/a0,-(1+c)/a0,(1+c)/2/a0],[1,-2*c/a0,(1-al)/a0],x)
def P(x,ph): return sum(K(hp(x[:,i]) if ph else x[:,i])**2 for i in (0,1))
db=lambda p:-0.691+10*np.log10(max(1e-12,p))
def mx(p,ms=200):
    n=48*ms;c=np.cumsum(np.r_[0,p]);return db(((c[n:]-c[:-n])/n).max())
D=sys.argv[1:];R={}
for d in D:
    for f in glob.glob(d+'/*.wav'):
        n=os.path.basename(f)[:-4];x=rd(f);r=[]
        for ph in (0,1):
            p=P(x,ph);r.append(db(p[4800:].mean()) if n=='bgm' else mx(p))
        R[d,n]=r+[20*np.log10(abs(x).max()+1e-9)]
for d in D: print(d,'BGM',[round(v,1) for v in R[d,'bgm']])
print('BGMとの差(dB): 全帯域 / スマホ想定')
for n in sorted({k[1] for k in R}-{'bgm'}): print(f"{n:10s}"," | ".join(f"{R[d,n][0]-R[d,'bgm'][0]:+6.1f} /{R[d,n][1]-R[d,'bgm'][1]:+6.1f}  peak{R[d,n][2]:6.1f}" for d in D))
