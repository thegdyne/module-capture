"""How our SS scores against the recordings.   python model/two-oscillators/ss_score.py

The third oscillator starts anywhere, so where it was is found for each take. Nothing else is."""
from ss import *
import collections
r,T=load('ss'); S=[(t,real(y,9000)) for t,y in T]
f=lambda v,k:min(v[k]/FULL,1)
def R_(v,p,N=9200,**k): return rss(v,p,N,moff=.25-.5*f(v,'morph'),**k)
def go(t,z,**k):
    v=t['volts']; p=0.
    if f(v,'damp')>.02:
        p=min((err(R_(v,p,1800,**k)[:1600],z,560,1500)[0],p) for p in np.arange(0,1,.04))[1]
        p=min((err(R_(v,p+x,5200,**k)[:5000],z,560,4900)[0],p+x) for x in np.arange(-.04,.041,.005))[1]
    o=LEVEL*R_(v,p,**k)[:9000]; return err(o,z,560,4000)[0],specerr(o,z,1000,8800)
if __name__=='__main__':
    D=collections.defaultdict(list)
    for t,z in S: D[t['group']+(' HELD' if t.get('held_back') else '')].append((*go(t,z),t['volts']))
    for g,L in D.items(): a=np.array([q[:2] for q in L]); print('%-12s %3d wave %.3f tone %.2f dB worst %.1f'%(g,len(L),*np.median(a,0),a[:,1].max()))
    for q in sorted(D['random'],key=lambda q:-q[1])[:8]: print(np.round(q[:2],2),{k:round(x/FULL,2) for k,x in q[2].items()})
