"""fx.py: action sounds and living backgrounds on top of sounds.py. A recording sounds/<name>_1.wav, _2.wav... replaces a built-in effect."""
import os,glob;import numpy as np;import sounds as S
from sounds import SR,tt,n_,noise,band,env,modes,spectrum,unit,rms,join,click,drift,place,pan,fade,whoosh_,creak,crunch,events
R=lambda a,b:S.rng.uniform(a,b)
def voice(L,f0,form,br=.15,shape=None,rough=0.):  # голосовой тракт: импульсы связок через форманты
    t=tt(L);f=np.interp(t,np.linspace(0,L,len(f0)),f0)*(1+.012*drift(L,7,-1,1)+rough*S.noise(L,band(30,90)));ph=np.cumsum(f)/SR;p=ph%1;src=np.where(p<.6,np.sin(np.pi*p/.6)**2,0);src=np.diff(src,prepend=0)*40+noise(L)*br;y=np.zeros(len(t))
    for fr,g,bw in form:
        k=np.array(fr);c=spectrum(src,band(max(60,k.min()*(1-bw)),k.max()*(1+bw),14));y+=rms(c)*g
    e=np.interp(t,np.linspace(0,L,len(shape or [0,1,1,0])),shape or [0,1,1,0]);return unit(y*e)
def bark():
    k=R(.88,1.14);L=R(.15,.21);a=voice(L,[250*k,430*k,360*k,210*k],[([520*k,900*k,600*k],1,.3),([1200*k,1700*k,1300*k],.7,.25),([2700*k]*3,.35,.25)],.5,[0,1,.9,.35,0],.06);return unit(np.tanh(2*join((0,a,1),(0,unit(modes(.16,[(130*k,1,.03)])),.35),(L*.9,rms(noise(.12,band(500,2600)))*env(.12,.01,.03),.05))))
def howl(L=2.4):
    k=R(.95,1.05);t=tt(L);y=voice(L,[310*k,470*k,560*k,575*k,560*k,520*k,380*k],[([500,700,760,740,600],1,.3),([1100,1300,1400,1300,1100],.35,.2),([2300]*3,.1,.2)],.05,[0,.5,1,1,.9,.6,0],.004);return y
def whine(L=.75):
    k=R(.92,1.12);return unit(join((0,voice(L*.5,[820*k,1040*k,900*k],[([1000,1300,1000],1,.35),([2600]*3,.35,.3)],.05,[0,1,.8,0]),.8),(L*.55,voice(L*.45,[960*k,1100*k,740*k],[([1000,1300,900],1,.35),([2600]*3,.3,.3)],.05,[0,1,.6,0]),1)))
def claws(L=.55): # когти по кирпичу
    return unit(join(*[(i*R(.09,.13)+R(0,.02),join((0,unit(modes(.05,[(R(1700,3400),1,.004),(R(700,1200),.7,.006)])),.8),(.004,rms(noise(.11,[(700,-20),(2400,0),(6500,-3),(14000,-18)]))*env(.11,.004,.03)*(.4+.6*drift(.11,60)),.25)),R(.5,1)) for i in range(5)]))
def ice(L=.9): # лёд пощёлкивает
    return unit(join(*[(R(0,L)**1.3,join((0,unit(modes(.12,[(R(1900,5200),1,R(.004,.016)),(R(5200,9000),.6,.006)])),1),(0,click(.0008,3000,12000),.7)),R(.15,1)) for _ in range(26)]))
def bones(n=6): return unit(join(*[(i*.045+R(0,.02),unit(modes(.07,[(R(480,900),1,.006),(R(1300,2300),.8,.004),(R(190,260),.5,.012)])),R(.35,1)) for i in range(n)]))
def strings(L=1.5): # скрипичный кластер
    t=tt(L);y=np.zeros((2,len(t)))
    for i in range(11):
        f=R(880,2500);v=np.cumsum(f*(1+.012*np.sin(2*np.pi*R(5,8)*t+i)+.02*(t/L)))/SR;w=((v%1)*2-1);y+=pan(spectrum(w,[(f*.5,-30),(f,0),(f*3,-9),(9000,-20),(16000,-50)]),R(-.9,.9))
    return unit(y*np.interp(t,[0,.012,.2,L*.6,L],[0,1,.75,.4,0]))
NOTE=[[659,622,659,494,587,523,440],[784,740,784,622],[659,622,523,466,440]]
def musicbox(k=0): # расстроенная шкатулка
    return unit(join(*[(i*.235*R(.9,1.12),modes(1.7,[(f*R(.985,1.012),1,.42),(f*2.01,.35,.2),(f*3.93,.25,.09),(f*6.3,.12,.04)])+np.pad(click(.0008,2500,9000)*.2,(0,n_(1.7)))[:n_(1.7)],R(.6,1)) for i,f in enumerate(NOTE[int(k)%3])]))
def glassknock(n=3,hard=1.):
    def one():return join((0,unit(modes(.42,[(R(150,175),1,.045),(R(325,370),.9,.04),(R(700,820),.55,.03),(R(1500,1750),.4,.028),(R(2850,3300),.3,.02)])),1),(0,click(.0012,900,7000),.5),*[(R(.015,.09),unit(modes(.04,[(R(2300,4200),1,.005)])),R(.05,.2)) for _ in range(5)])
    return unit(join(*[(i*.155*R(.92,1.1),one(),R(.8,1)) for i in range(int(n))]))
def doorbang():return unit(join((0,S.FX['thud'](),1),(0,S.knock_(1),.8),(0,unit(modes(.5,[(61,1,.11),(117,.8,.07)])),1),*[(R(.03,.16),S.latch(),R(.1,.35)) for _ in range(4)]))
def door_creak(L=1.5):return unit(join((0,creak(L*.62,26,58),1),(L*.6,creak(L*.45,52,30),.8)))
def chain():return unit(join((0,creak(.5,120,170),.8),(.62,creak(.42,165,118),.6)))
def squeak(L=.9):
    t=tt(L);f=np.interp(t,np.linspace(0,L,7),[1250,1500,1330,1620,1440,1700,1500]);ph=np.cumsum(f)/SR;y=np.tanh(3*np.sin(2*np.pi*ph))*(.35+.65*(np.sin(2*np.pi*np.cumsum(np.interp(t,[0,L],[34,60]))/SR)>-.3));return unit(spectrum(y,[(700,-18),(1500,0),(5000,-7),(12000,-26)])*np.interp(t,[0,.05,.45*L,.52*L,.6*L,L],[0,1,.8,.05,.9,0]))
def siren():
    L=1.3;t=tt(L);f=700+320*np.sin(2*np.pi*1.4*t);return unit(spectrum(np.tanh(2*np.sin(2*np.pi*np.cumsum(f)/SR)),[(400,-10),(900,0),(2600,-8),(6000,-24)])*np.interp(t,[0,.05,1,L],[0,1,.8,0]))
def radio():
    L=.5;return unit(join((0,S.beep_(1150,.05),.4),(.05,rms(noise(L,band(500,2600)))*(.3+.7*(drift(L,16)>.5))*.3,1),(.05+L,click(.003,900,4000),.5)))
def screamer(L=1.1): # рёв: несколько глоток сразу
    y=sum(voice(L,[f*.8,f*1.5,f*1.65,f*1.2],[([700,1250,1100],1,.35),([1700,2600,2300],.9,.3),([3600]*3,.5,.25)],.7,[0,1,1,.8,0],.12)*g for f,g in((230,1),(341,.8),(518,.6),(95,.9)));return unit(np.tanh(2.6*unit(y)))
def whisper(L=1.):return unit(join(*[(i*.19,rms(noise(.17,[(500,-22),(R(1200,1900),0),(R(2600,3600),-3),(8000,-12),(15000,-28)]))*np.sin(np.pi*tt(.17)/.17)**.8,R(.5,1)) for i in range(5)]))
def laugh():return unit(join(*[(i*.13,voice(.1,[150-6*i,128-6*i],[([560,480],1,.3),([1150,1050],.6,.25),([2500,2500],.25,.2)],.6,[0,1,.5,0],.06),1-.1*i) for i in range(6)]))
def gasp():L=.45;return unit(rms(noise(L,[(400,-20),(1100,-2),(2300,0),(5200,-9),(12000,-24)]))*np.interp(tt(L),[0,.3,.4,L],[0,1,.6,0]))
def pulse():return unit(modes(.4,[(49,1,.09),(98,.4,.04)])+np.pad(click(.004,120,900),(0,n_(.4)))[:n_(.4)]*.3)
def breathing(L=1.25): # чужое хриплое дыхание у самого уха
    t=tt(L);r=(.45+.55*np.maximum(0,np.sin(2*np.pi*np.cumsum(np.interp(t,[0,L],[30,21]))/SR))**3);return unit(rms(noise(L,[(120,-14),(380,0),(900,-3),(2100,-6),(5200,-18),(12000,-36)]))*r*np.interp(t,[0,.35*L,.5*L,L],[0,1,.7,0]))
OWN='sounds';FX=dict(S.FX);FX.update({k:v for k,v in globals().items() if k in'bark howl whine claws ice bones strings musicbox glassknock doorbang door_creak chain squeak siren radio screamer whisper laugh gasp pulse breathing'.split()})
SPACE=dict(bark=('courtyard',5),howl=('courtyard',9),whine=('courtyard',5),chain=('courtyard',8),siren=('street',9),gust=('street',3),step_concrete=('stairwell',2),door_creak=('stairwell',2.5),doorbang=('stairwell',3),musicbox=('hall',3),strings=('hall',2),claws=('courtyard',2.5),glassknock=('room',1.2),step_snow=('street',1.5),thud=('stairwell',1.5))
def fx(name,n,args={},dist=None):
    S.seed(5000+n);f=sorted(glob.glob(f'{OWN}/{name}_*.wav'))
    if f:from media import read;y=read(f[n%len(f)],1)[0]
    else:y=FX[name](**args)
    y=y/(np.abs(y).max()+1e-9);sp,d=SPACE.get(name,('room',1.5));return y,sp,dist or d
# ---------- фоны ----------
def pad(y,n):return np.pad(y,((0,0),(0,max(0,n-y.shape[1]))))[:,:n]
def sprinkle(d,first,gap,makers):  # редкие события: каждый раз новое, с большими паузами
    y=np.zeros((2,n_(d)));t=first;k=0
    while t<d-.3:
        m,g,sp,di=makers[int(S.rng.integers(len(makers)))] if k%len(makers)==0 else makers[k%len(makers)];s=place(unit(m()),sp,di*R(.8,1.3),R(-.85,.85));i=n_(t);s=s[:,:max(0,n_(d)-i)];y[:,i:i+s.shape[1]]+=s*g*R(.6,1);t+=gap*R(.55,1.6);k+=1
    return y
def windy(d,deep=1.,wh=.5): # порывы с настоящими паузами и свистом в щелях
    t=tt(d);g=np.clip(drift(d,.32)*1.5-.38,0,1)**1.5;lo=rms(noise(d,[(40,-12),(120,0),(420,-5),(1300,-17),(5000,-38)],2))*g*deep;w=np.zeros((2,len(t)))
    for i in range(3):
        f=R(420,900)*(1+.16*drift(d,.5,-1,1));c=np.exp(2j*np.pi*np.cumsum(f)/SR);b=spectrum(noise(d),[(3,0),(14,-6),(40,-40)]);b2=spectrum(noise(d),[(3,0),(14,-6),(40,-40)]);w+=pan(rms((c*(rms(b)+1j*rms(b2))).real)*np.clip(drift(d,.45)*1.7-.75,0,1)**2,R(-.9,.9))
    return lo+w*wh
groan=lambda:creak(R(.9,1.7),R(13,20),R(17,34));tick=lambda:S.tick_wood();step_up=lambda:join(*[(i*R(.5,.62),spectrum(S.step('wood'),[(50,0),(180,-3),(500,-20),(2000,-50)]),1) for i in range(4)])
pipe=lambda:join(*[(i*R(.16,.5),unit(modes(1.2,[(R(210,260),1,.2),(R(505,560),.6,.16),(R(880,960),.4,.1)])),R(.3,1)) for i in range(3)])
branch=lambda:creak(R(.4,.8),R(40,60),R(60,95));farbark=lambda:join((0,bark(),1),(R(.28,.4),bark(),.8),(R(.75,1),bark(),.6))
drip=lambda:S.FX['drip']();slam=lambda:S.FX['door_slam']()
AMB={
 'winter':lambda d:windy(d,.95,.55)+sprinkle(d,2.,5.5,[(branch,.55,'courtyard',4),(farbark,.4,'courtyard',22),(chain,.35,'courtyard',12)]),
 'room':lambda d:spectrum(windy(d,.35,.35),[(60,0),(700,0),(2500,-16)])+S.tone(d,9)*.1+sprinkle(d,1.,3.2,[(groan,.4,'room',3),(tick,.5,'room',2),(step_up,.8,'room',4),(pipe,.3,'corridor',5)]),
 'hall':lambda d:S.tone(d,7)*.12+sprinkle(d,.7,2.8,[(tick,.5,'room',2),(groan,.35,'corridor',4),(pipe,.3,'corridor',6)]),
 'night':lambda d:spectrum(windy(d,.55,.75),[(60,0),(900,0),(3000,-14)])+sprinkle(d,.6,2.4,[(groan,.55,'room',2.5),(step_up,.7,'room',4),(tick,.6,'room',2)]),
 'stair':lambda d:pan(rms(S.hum(d,100,((1,1),(2,.8),(3,.6),(5,.35),(9,.2))))*(.1*(drift(d,5)>.35)),.35)+sprinkle(d,.4,1.5,[(drip,.75,'stairwell',4),(drip,.6,'stairwell',6),(slam,.35,'stairwell',16),(pipe,.35,'stairwell',7)]),
 'pipes':lambda d:sprinkle(d,.3,1.9,[(pipe,.75,'corridor',4),(groan,.5,'corridor',4),(drip,.5,'stairwell',6)])+S.tone(d,10)*.08,
 'none':lambda d:S.tone(d,16)*.07,
 'car':lambda d:rms(noise(d,[(24,0),(60,-1),(150,-9),(600,-24),(2500,-40)],2))*.55*(1+.12*np.sin(2*np.pi*11*tt(d)))+sprinkle(d,1.,3,[(radio,.35,'dry',1)]),
 'dorm':lambda d:spectrum(place(S.murmur(d,6),'corridor',4)[:,:n_(d)],[(80,0),(500,-2),(1100,-16),(4000,-40)])*.55+sprinkle(d,1.2,4,[(step_up,.6,'corridor',4),(slam,.25,'corridor',14)]),
 'street':lambda d:S.far_city(d,3)*.5+windy(d,.5,.3)}
