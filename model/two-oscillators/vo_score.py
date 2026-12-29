"""How our VO scores against the recordings, masters included.   python model/two-oscillators/vo_score.py"""
from vo import *

# rise = p0 + p1*damp - p2*damp^2 and fall = p3 + p4*damp^2, in cycles of B. p5 is where the rise is heading. p6 is Morph's loudness
P=[0.011, 0.2137, 0.035, 0.0394, 2.277, 1.5225, 1.7901]


def sim(v,**k):
    f=lambda q:min(v[q]/FULL,1); d=f('damp'); p=P
    return rvo(v,f('mod'),9200,na=256,nb_=512,rise=p[0]+p[1]*d-p[2]*d*d,fall=p[3]+p[4]*d*d,target=p[5],gain=1+p[6]*f('morph')*(1-d),**k)[:9000]


for st,k in (('vo',{}),('vo-master-a',dict(sync=2,wa=1.5)),('vo-master-b',dict(sync=1,ra=.5))):
    T=[q for i,q in enumerate(load(st)[1]) if st!='vo' or i>3]   # the first four of VO are SS: the switch hadn't been flicked
    for held in (False,True):
        a=np.array([(err(sim(t['volts'],**k),real(y,9000),1000,8800)[0],specerr(LEVEL*sim(t['volts'],**k),real(y,9000),1000,8800)) for t,y in T if bool(t.get('held_back'))==held])
        print('%-12s %-10s %3d takes   wave %4.1f%% out   tone %.2f dB out, worst %.1f'%(st,'held back' if held else '',len(a),100*np.median(a[:,0]),np.median(a[:,1]),a[:,1].max()))
