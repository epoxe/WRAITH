"""Original offline W.R.A.I.T.H. sound design; legacy module name for compatibility."""
import math
import random
import struct
from neural_voice import volume_scale

SOUNDS={'received':'Deep beep','success':'Deep metallic gong'}
IDLE=('received','success')
# Legacy event names remain accepted, but never generate their old textures.
EVENT_CUES={'laugh':'success','sigh':'received','whisper':'received','combat':'received','fault':'received'}
TAU=2*math.pi

class ChirpClock:
    def __init__(self,rng=None):
        self.rng=rng or random.Random()
        self.deadline=None
    def poll(self,now,enabled,quiet):
        if not enabled:
            self.deadline=None;return False
        if self.deadline is None:
            self.deadline=now+self.rng.uniform(120,180);return False
        if now<self.deadline or not quiet:return False
        self.deadline=now+self.rng.uniform(120,180)
        return True

class CombatCue:
    """One sound per confirmed threat episode, never a loop or stale reconnect."""
    def __init__(self):
        self.context=None;self.active=False;self.pending=None;self.last=-1e9
    def poll(self,now,combat,connection,quiet,enabled=True):
        if connection!=self.context:
            self.context=connection;self.active=False;self.pending=None
        if combat and not self.active and enabled and now-self.last>=45:
            self.pending=now+8
        self.active=bool(combat)
        if not combat or not enabled or (self.pending is not None and now>self.pending):
            self.pending=None
        if self.pending is not None and quiet:
            self.pending=None;self.last=now;return True
        return False

def synthesize_sound(kind,rate=44100,volume=1.,rng=None):
    """Generate distinct short dark cues, tapered, peak-limited, no speech files."""
    rng=rng or random.Random()
    if kind=='idle':kind=rng.choice(IDLE)
    kind=EVENT_CUES.get(kind,kind)
    if kind not in SOUNDS:raise ValueError('Unknown sound effect')
    duration=rng.uniform(*({'received':(.20,.29),'success':(.56,.78)}[kind]))
    n=max(2,int(rate*duration))
    gain=volume_scale(volume)*.22
    if not gain:return bytes(n*2)
    pitch=rng.uniform(.94,1.06)
    raw=[]
    for i in range(n):
        t=i/rate;x=i/(n-1)
        if kind=='success':
            f=118*pitch
            y=sum(a*math.sin(TAU*f*r*t)*math.exp(-d*t) for r,a,d in
                  ((1,.95,3.5),(2.12,.55,5),(3.47,.30,7),(5.41,.15,12)))
        else:
            y=math.sin(TAU*165*pitch*t)
        env=min(1,t/.018,(duration-t)/.045)
        raw.append(y*max(0,env)*(1-.3*x))
    peak=max(1.,max(abs(y) for y in raw))
    samples=[round(32767*gain*y/peak) for y in raw]
    samples[0]=samples[-1]=0
    return struct.pack('<%dh'%n,*samples)

def synthesize_chirp(rate=44100,volume=1.,rng=None,acknowledgment=False):
    """Compatibility entry point: returns new darker cues rather than chirps."""
    return synthesize_sound('success' if acknowledgment else 'idle',rate,volume,rng)

def play_chirp(volume,acknowledgment=False,*,kind=None,stop=None):
    import sounddevice as sd
    output=sd.query_devices(kind='output')
    rate=int(output['default_samplerate'])
    data=synthesize_sound(kind or ('success' if acknowledgment else 'idle'),rate,volume)
    if stop and stop():return
    # Chunked playback yields promptly to priority warnings.
    with sd.RawOutputStream(samplerate=rate,channels=1,dtype='int16',latency='low') as stream:
        chunk=max(2,int(rate*.02)*2)
        for i in range(0,len(data),chunk):
            if stop and stop():stream.abort();return
            stream.write(data[i:i+chunk])
