"""Our own model of the Loquelic Iteritas in VO. The curves and how it was found are in modules/loquelic-iteritas.md. Used by vo_score.py."""
from pm import *

def times(m): return .0071+.2183*m-.06*m*m, .04+2.268*m*m     # rise and fall, in cycles of B
@nb.njit(cache=True)
def vo(fa,fb,m,thr,amt,rise,fall,na,nb_,n,t0,sync,target,pa0,e0,gain,ra=0.,wa=1.,every=1):
    """sync: 0 free, 1 master A... see below"""
    N=n*OS; out=np.zeros(N); dt=1/(96000.*OS); da=1/(fa*na); db=1/(fb*nb_)
    up=1-np.exp(-1/(rise*nb_)); dn=np.exp(-1/(fall*nb_))
    pa=pa0; pb=0.; e=e0; rising=True; cnt=0; o=osc(pa+amt*2*(e-.5),m); t=t0; ta=t0+da; tb=t0+db
    while t<n/96000.:
        u=o/thr; z=((u+1)%4+4)%4; f=1-abs(z-2); u=f*e*gain; u=min(1.,max(-1.,u)); u=u*(2-abs(u)); val=u
        tn=min(ta,tb); i=int(np.floor(t/dt)); j=int(np.floor(tn/dt))
        if i==j:
            if 0<=i<N: out[i]+=val*(tn-t)/dt
        else:
            if 0<=i<N: out[i]+=val*((i+1)*dt-t)/dt
            for q in range(max(i+1,0),min(j,N)): out[q]=val
            if 0<=j<N: out[j]+=val*(tn-j*dt)/dt
        t=tn
        if ta<=tb:
            pa+=1./na
            if pa>=wa:
                pa-=1.; cnt+=1
                if sync==2 and cnt%every==0: rising=True; pb=0.
            o=osc(pa+amt*2*(e-.5),m); ta+=da
        else:
            pb+=1./nb_
            if pb>=1.:
                pb-=1.; rising=True
                if sync==1: pa=ra; o=osc(pa+amt*2*(e-.5),m)
            if rising:
                e+=(target-e)*up
                if e>=1.: e=1.; rising=False
            else: e*=dn
            tb+=db
    return out
def rvo(v,amt=0.,n=13200,na=256,nb_=512,sync=0,rise=None,fall=None,fa=222.48,fb=177.725,pa0=.5,e0=None,target=1.5,gain=1.,ra=0.,wa=1.,every=1):
    m,thr,_,_=amps(v); q=times(min(v['damp']/FULL,1)); rise=rise or q[0]; fall=fall or q[1]
    if e0 is None: e0=0.
    return lp(vo(fa,fb,m,thr,amt,rise,fall,na,nb_,n,T0/R,sync,target,pa0,e0,gain,ra,wa,every),R*OS,to=OS)
