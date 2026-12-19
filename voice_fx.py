"""Local, bounded pitch resampling and occasional short simulated voice faults."""
from array import array
import math
import random
import sys

DEPTHS={'Normal':0,'Deep':-3,'Very deep':-5}

def pitch_ratio(depth):
    return 2**(DEPTHS.get(depth,-3)/12)

class VoiceFX:
    def __init__(self,rng=None):
        self.rng=rng or random.Random()
        # Accumulate actual voiced playback time, not idle wall time.
        self.wait=self.rng.uniform(2.5,7.5)
        self.remaining=0.
        self.offset=0.

    def blocks(self,pcm,rate,depth='Deep',glitches=True):
        """Yield mono PCM and fault flag, preserving phase at block boundaries."""
        if len(pcm)%2 or rate<=0:
            raise ValueError('Expected mono 16-bit PCM at a positive sample rate')
        samples=array('h');samples.frombytes(pcm)
        if sys.byteorder!='little':samples.byteswap()
        if not samples:return
        base=pitch_ratio(depth)
        if not glitches:self.remaining=0.
        block=max(1,round(rate*.020))
        pos=0.; previous=base
        while pos<len(samples):
            start=int(pos)
            audible=any(abs(s)>450 for s in samples[start:start+block])
            if glitches and self.remaining<=0 and self.wait<=0 and audible:
                self.remaining=self.rng.uniform(.12,.23)
                self.offset=self.rng.choice((-5,-4,5,7))
                self.wait=self.rng.uniform(8,18)*(1-min(100,max(0,getattr(self,"corruption",0)))*.005)
            fault=glitches and self.remaining>0
            target=base*2**(self.offset/12) if fault else base
            out=array('h')
            # Brief smooth transitions avoid clicks, then hold pitch for the block.
            ramp=max(1,round(rate*.008))
            for i in range(block):
                if pos>=len(samples):break
                index=int(pos);frac=pos-index
                right=samples[min(index+1,len(samples)-1)]
                out.append(round(samples[index]+frac*(right-samples[index])))
                step=previous+(target-previous)*min(1,(i+1)/ramp)
                pos+=step
            previous=target
            seconds=len(out)/rate
            if fault:self.remaining=max(0.,self.remaining-seconds)
            elif glitches and audible:self.wait-=seconds
            if sys.byteorder!='little':out.byteswap()
            yield out.tobytes(),fault
        # Don't carry a half-finished fault into the next sentence/response.
        self.remaining=0.

PROFILES=('Original','Synthetic','Tactical','Heavy Cyborg')

class RobotFX:
    """Stateful parallel ring modulation and short resonant delay; no tempo change."""
    def __init__(self,rate,profile):
        self.profile=profile;self.phase=0.;self.step=2*math.pi*83/rate
        self.delay=[0.]*max(1,round(rate*.012));self.index=0
        self.mix={'Synthetic':(.18,.12),'Tactical':(.28,.18),'Heavy Cyborg':(.48,.24)}.get(profile,(0.,0.))
    def process(self,pcm):
        if self.mix==(0.,0.):return pcm
        x=array('h');x.frombytes(pcm)
        if sys.byteorder!='little':x.byteswap()
        ring,echo=self.mix
        for i,v in enumerate(x):
            old=self.delay[self.index];self.delay[self.index]=v;self.index=(self.index+1)%len(self.delay)
            y=v*(1-ring)+v*ring*math.sin(self.phase)+echo*old
            self.phase=(self.phase+self.step)%(2*math.pi)
            x[i]=round(max(-32768,min(32767,y/(1+echo))))
        if sys.byteorder!='little':x.byteswap()
        return x.tobytes()

class TransmissionFX:
    """Streaming octave undertone, combat modulation and brief fault repeats."""
    def __init__(self,rate,profile,layer=True,combat=False,stutter=True):
        self.rate=rate; self.enabled=profile!='Original'; self.layer=layer and self.enabled
        self.combat=combat and self.enabled; self.stutter=stutter and self.enabled
        self.phase=0.; self.low=0.; self.last_sign=False; self.divider=1.; self.previous=b''; self.fault=False; self.repeat=0
        self.amount={'Synthetic':.12,'Tactical':.20,'Heavy Cyborg':.30}.get(profile,0.)
        self.robot=RobotFX(rate,'Heavy Cyborg' if self.combat else profile)
    def process(self,pcm,fault=False):
        if not self.enabled:return pcm
        if fault and not self.fault:self.repeat=2
        self.fault=fault
        if self.stutter and fault and self.repeat and len(self.previous)==len(pcm):
            pcm=self.previous; self.repeat-=1
        else:self.previous=pcm
        x=array('h');x.frombytes(pcm)
        if sys.byteorder!='little':x.byteswap()
        for i,v in enumerate(x):
            # A smoothed frequency-divider subharmonic follows voiced zero crossings.
            self.low+=.12*(v-self.low)
            sign=self.low>0
            if sign and not self.last_sign:self.divider=-self.divider
            self.last_sign=sign
            y=v
            if self.layer:y=(1-self.amount)*v+self.amount*abs(self.low)*self.divider
            if self.combat:
                y=.82*y+.18*y*math.sin(self.phase)
                self.phase=(self.phase+2*math.pi*47/self.rate)%(2*math.pi)
            x[i]=round(max(-32768,min(32767,y)))
        if sys.byteorder!='little':x.byteswap()
        return self.robot.process(x.tobytes())

def transmission_cue(rate,kind):
    """Clean low-frequency tones; no noise or radio textures."""
    segments={'open':[(.08,165)],'close':[(.06,125)],'alert':[(.10,165),(.04,0),(.10,125)]}[kind]
    out=array('h')
    for seconds,hz in segments:
        n=max(1,round(rate*seconds))
        for i in range(n):
            env=math.sin(math.pi*i/max(1,n-1))**2
            tone=math.sin(2*math.pi*hz*i/rate) if hz else 0
            out.append(round(32767*(.18 if kind=='alert' else .10)*env*tone))
    if sys.byteorder!='little':out.byteswap()
    return out.tobytes()

class CombatVoice:
    """Hold combat processing briefly after actual threat or damage telemetry."""
    def __init__(self):self.until=0.;self.context=None
    def update(self,frame,damage,connection,now):
        from tactical import warning_level
        ship=frame.get('vehicle',{}).get('state',{})
        identity=ship.get('name') or ship.get('class_name')
        context=(connection,identity)
        if context!=self.context:self.until=0.;self.context=context
        if not frame:self.until=0.
        n=ship.get('annunciators',{})
        if frame and (damage or (identity and any(warning_level(n.get(k)) for k in ('hit','misl')))):
            self.until=now+25
        return now<self.until
