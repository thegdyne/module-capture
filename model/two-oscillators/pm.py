"""Our own model of the Loquelic Iteritas in PM, and how it scores against the recordings.   python model/two-oscillators/pm.py

Written from the description and code the maker prints in the manual (https://noiseengineering.us/manuals/loquelic-iteritas/), and from
Gareth's recordings, which gave every curve and number the manual leaves out. None of the maker's code is in here.
Needs numba and scipy as well as requirements.txt.
"""
import collections, json, sys
from pathlib import Path

import numpy as np, soundfile as sf
R=96000; D=str(Path(__file__).resolve().parents[2])+'/'
def load(st):
    r=json.load(open(D+'results/loquelic-iteritas-%s.json'%st)); y=sf.read(D+'recordings/loquelic-iteritas/%s.flac'%st)[0]
    n=r['each_is_samples']; return r,[ (t,y[i*n:(i+1)*n]) for i,t in enumerate(r['takes'])]
FC=4.11
def unhp(y,fc=FC):
    z=y+2*np.pi*fc/R*np.cumsum(y); return z
def pitch(y,f0):
    y=y-y.mean(); t=np.arange(len(y))/R; f=f0
    for _ in range(4):
        z=y*np.exp(-2j*np.pi*f*t); h=len(y)//2; w=np.hanning(h)
        f+=np.angle((z[h:2*h]*w).sum()*np.conj((z[:h]*w).sum()))/(2*np.pi*h/R)
    return f
def cycle(y,f0,K=180,S=1440):
    """one clean cycle, highpass undone, as complex harmonic coefs; phase so fundamental is a sine"""
    y=y[S:]; f=pitch(y,f0); N=int(np.floor(len(y)*f/R)); m=int(round(N*R/f)); t=np.arange(m)/R; w=np.hanning(m); w/=w.sum()
    k=np.arange(1,K+1); k=k[k*f<21000]
    h=np.array([2*(y[:m]*w*np.exp(-2j*np.pi*q*f*t)).sum() for q in k])
    h=h*(1-1j*FC/(k*f))
    return f,k,h
def wave(k,h,ph,n=2048):
    th=np.arange(n)/n*2*np.pi
    return np.real(np.exp(1j*np.outer(th,k))@(h*np.exp(-1j*k*ph)))
import numba as nb
FULL=4.93; LEVEL=.28923; T0=428.5
@nb.njit(cache=True,fastmath=False)
def par(x): return x*(2-np.abs(x))
@nb.njit(cache=True)
def osc(p,m):
    p=p-np.floor(p)
    if m<=.5:
        t=4*p if p<.25 else (2-4*p if p<.75 else 4*p-4)
        k=2*m; return k*t+(1-k)*t*(2-abs(t))
    w=.5*(1-m)
    if w<1e-9: w=1e-9
    if p<w: return p/w
    if p<1-w: return 1-2*(p-w)/(1-2*w)
    return (p-1)/w
OS=4
@nb.njit(cache=True)
def pm(fa,fb,m,thr,d1,d2,a1,a2,na,nb_,n,t0,pa0,pb0,sm,p10,p20):
    """events in seconds; returns area-sampled at R*OS"""
    N=n*OS; out=np.zeros(N); dt=1/(96000.*OS)
    da=1/(fa*na); db=1/(fb*nb_)
    pa=pa0; pb=pb0; oa=osc(pa,m); ob=osc(pb,m); p1=p10; p2=p20
    ta=t0+da; tb=t0+db; t=t0; val=0.
    first=True
    while t<n/96000.:
        # current value
        u=a1*oa+a2*ob+a1*a2*oa*ob
        if u>1: u=1.
        if u<-1: u=-1.
        u=u*(2-abs(u))/thr
        z=((u+1)%4+4)%4; val=1-abs(z-2)
        tn=min(ta,tb)
        # fill t..tn
        i=int(np.floor(t/dt)); j=int(np.floor(tn/dt))
        if i==j:
            if 0<=i<N: out[i]+=val*(tn-t)/dt
        else:
            if 0<=i<N: out[i]+=val*((i+1)*dt-t)/dt
            for q in range(max(i+1,0),min(j,N)): out[q]=val
            if 0<=j<N: out[j]+=val*(tn-j*dt)/dt
        t=tn
        if ta<=tb:
            pa+=1./na; oa=osc(pa+p1,m); ta+=da
        else:
            pb+=1./nb_; ob=osc(pb+p2,m); tb+=db
        p1+=(d1*ob-p1)*sm; p2+=(d2*oa-p2)*sm
    return out
def lp(y,rate,fc=20000,to=1):
    F=np.fft.rfft(y); f=np.fft.rfftfreq(len(y),1/rate); F[f>fc]=0; F*=np.cos(np.pi/2*np.clip((f-18000)/2000,0,1))
    z=np.fft.irfft(F,len(y)); return z[::to]
def hpf(y,fc=FC):
    a=np.exp(-2*np.pi*fc/R); from scipy.signal import lfilter
    return lfilter([(1+a)/2,-(1+a)/2],[1,-a],y)
def amps(v):
    mo=min(v['damp']/FULL,1); m=min(v['morph']/FULL,1); f=min(v['fold']/FULL,1)
    return m,1-.9*f,par(1-mo),par(mo)
def render(v,fa,fb,d1,d2,na,nb_,n=20000,t0=T0/R,sm=.125,pa0=.5,pb0=.5,p10=0.,p20=0.):
    m,thr,a1,a2=amps(v)
    return lp(pm(fa,fb,m,thr,d1,d2,a1,a2,na,nb_,n,t0,pa0,pb0,sm,p10,p20),R*OS,to=OS)
def real(y,n=20000):
    z=unhp(y); return lp(z,R)[:n]
def err(sim,z,a=700,b=9000):
    """level, offset free"""
    s=sim[a:b]; q=z[a:b]; X=np.stack([s,np.ones(b-a)],1); c,*_=np.linalg.lstsq(X,q,rcond=None); return np.sqrt(np.mean((X@c-q)**2))/q.std(),c
def pushes(v):
    m=min(v/FULL,1); q=[0,.25,.5,.75,1]
    return np.interp(m,q,[0,1,.5,.25,0]),np.interp(m,q,[0,0,.25,.75,1])
def specerr(s,z,a=700,b=12000):
    """by the sound: level in third octave bands, in dB apart, over bands within 50 dB of the loudest"""
    w=np.hanning(b-a); f=np.fft.rfftfreq(b-a,1/R); P=lambda y:np.abs(np.fft.rfft((y[a:b]-y[a:b].mean())*w))**2
    e=60*2**(np.arange(0,25)/3); p,q=P(s),P(z); i=np.searchsorted(f,e); A=np.array([p[i[k]:i[k+1]].sum() for k in range(24)]); B=np.array([q[i[k]:i[k+1]].sum() for k in range(24)])
    ok=B>B.max()*1e-5; return np.sqrt(np.mean((10*np.log10((A[ok]+1e-9)/(B[ok]+1e-9)))**2))

if __name__=='__main__':
    r,T=load('pm'); D_=collections.defaultdict(list)
    for t,y in T:
        v=t['volts']; z=real(y,13000); d1,d2=pushes(v['mod']); s=LEVEL*render(v,111.24,177.725,d1,d2,512,512,13200)[:13000]
        D_[t['group']+(' held back' if t.get('held_back') else '')].append((err(s,z,470,9000)[0],specerr(s,z)))
    for g,L in D_.items():
        a=np.array(L); print('%-17s %3d takes   wave %4.1f%% out   tone %.2f dB out, worst %.1f'%(g,len(L),100*np.median(a[:,0]),np.median(a[:,1]),a[:,1].max()))
