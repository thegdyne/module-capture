"""Our own model of the Loquelic Iteritas in SS. The curves and how it was found are in modules/loquelic-iteritas.md. Used by ss_score.py."""
from pm import *
T0S=481.665; FM=4*177.725; F3=600.04
@nb.njit(cache=True)
def sse(fa,fm,f3,m,thr,a,scale,mod,p3,nc,nm,n3,n,t0,moff,dc,dm,d3):
    N=n*OS; out=np.zeros(N); dt=1/(96000.*OS); Dc=1/(fa*nc); Dm=1/(fm*nm); D3=1/(f3*n3)
    pc=.5; pm_=.5; pb=p3; M=osc(pm_+moff+m,m); C=osc(pc+M*mod,m); B=osc(pb,m); t=t0; tc=t0+Dc*dc; tm=t0+Dm*dm; tb=t0+D3*d3
    while t<n/96000.:
        u=scale/3*(C-a*B)/(1+1/128+a*a-2*a*M); u=min(1.,max(-1.,u)); u=u*(2-abs(u))/thr; z=((u+1)%4+4)%4; val=1-abs(z-2)
        tn=min(tc,tm,tb); i=int(np.floor(t/dt)); j=int(np.floor(tn/dt))
        if i==j:
            if 0<=i<N: out[i]+=val*(tn-t)/dt
        else:
            if 0<=i<N: out[i]+=val*((i+1)*dt-t)/dt
            for q in range(max(i+1,0),min(j,N)): out[q]=val
            if 0<=j<N: out[j]+=val*(tn-j*dt)/dt
        t=tn
        if tc<=tm and tc<=tb: pc+=1./nc; C=osc(pc+M*mod,m); tc+=Dc
        elif tm<=tb: pm_+=1./nm; M=osc(pm_+moff+m,m); tm+=Dm
        else: pb+=1./n3; B=osc(pb,m); tb+=D3
    return out
def rss(v,p3=0.,N=9200,nc=256,nm=64,n3=64,sc=0.,dl=(1,1,1),moff=.25,fa=111.243):
    f=lambda k:min(v[k]/FULL,1); m=f('morph'); d=f('damp')
    return lp(sse(fa,FM,F3,m,1-.9*f('fold'),.875*d,1+5*m*(1-sc*d),f('mod'),p3,nc,nm,n3,N,T0S/R,moff,*dl),R*OS,to=OS)
