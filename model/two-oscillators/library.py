"""How the library's own C++ scores against the recordings.   python model/two-oscillators/library.py

Builds ComplexOscillator.h from open-starter, cloned beside this repo, plays every setting that was recorded through it and compares.
Needs a C++ compiler."""
import subprocess
from pm import *
import collections, tempfile

HERE=Path(__file__).resolve().parent; LAB=HERE.parents[2]/"open-starter/source/library/rumination-lab"; PLAY=str(Path(tempfile.mkdtemp())/"play")
subprocess.run(["c++","-std=c++20","-O2","-I",str(LAB),str(HERE/"play.cpp"),"-o",PLAY],check=True)
P=dict(pm=0,ss=1,vo=2); f=lambda v,k:min(v[k]/FULL,1)
def run(rows,rate=96000,sec=.1):
    t=''.join('%d %d %.6f %.6f %.6f %.6f %.4f %.6f\n'%(*r,sec,p) for r,p in rows); o=subprocess.run([PLAY,str(rate)],input=t.encode(),capture_output=True).stdout
    return np.frombuffer(o,np.float32).reshape(len(rows),-1).astype(float)
def row(w,m,v): return (P[w],m,f(v,'morph'),f(v,'fold'),f(v,'mod'),f(v,'damp'))
def shift(y,s): F=np.fft.rfft(y,1<<15); return np.fft.irfft(F*np.exp(-2j*np.pi*np.fft.rfftfreq(1<<15)*s),1<<15)[:9600]
def prep(o,s,start): # start index of reset in the real take
    return lp(unhp(np.r_[np.zeros(start),o])[:9400],R) if s is None else lp(unhp(shift(np.r_[np.zeros(start),o,np.zeros(3000)],s)),R)[:9400]
if __name__=='__main__':
    for st,w,m in (('pm','pm',0),('vo','vo',0),('ss','ss',0),('vo-master-a','vo',1),('vo-master-b','vo',2)):
        T=[q for i,q in enumerate(load(st)[1]) if st!='vo' or i>3]; T0_=482 if w=='ss' else 428
        Z=[real(y,9400) for t,y in T]
        thirds=np.arange(0,1/600.,1/600./25) if w=='ss' else [0.]
        O=[run([(row(w,m,t['volts']),p) for t,_ in T]) for p in thirds]
        # one shift for the lot, from home and damp
        ref=[i for i,(t,_) in enumerate(T) if t['group'] in('home','fold','both')][:6]
        s=min((np.mean([err(prep(O[0][i],x,T0_-24),Z[i],700,8000)[0] for i in ref]),x) for x in np.arange(-3,30,.25))[1]
        D=collections.defaultdict(list)
        for i,(t,_) in enumerate(T):
            c=[prep(o[i],s,T0_-24) for o in O]; j=int(np.argmin([err(q,Z[i],600,2000)[0] for q in c])); D[t['group']+(' held back' if t.get('held_back') else '')].append((err(c[j],Z[i],700,9000)[0],specerr(LEVEL*c[j],Z[i],1000,8800)))
        print(st,'shift',s)
        for g,L in D.items():
            if g in('random','random held back','home','mod'): a=np.array(L); print('   %-17s %3d wave %.3f tone %.2f worst %.1f'%(g,len(L),*np.median(a,0),a[:,1].max()))
