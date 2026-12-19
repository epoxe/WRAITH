"""Animated W.R.A.I.T.H. portrait using the supplied reaper artwork."""
import math
import random
import struct
import time

from functools import lru_cache
from PIL import Image, ImageDraw, ImageTk

from pathlib import Path
from crt_fx import crt_frame
N=256

def pcm_level(data):
    """RMS of a little-endian PCM chunk, mapped to a mouth-open range."""
    samples=struct.iter_unpack('<h', data[:len(data)//2*2])
    total=0; count=0
    for (value,) in samples:
        total+=value*value; count+=1
    return min(1.0,math.sqrt(total/max(count,1))/6500)

def mouth_shape(level):
    return 0 if level<.035 else 1 if level<.25 else 2 if level<.60 else 3

@lru_cache(maxsize=1)
def artwork():
    with Image.open(Path(__file__).with_name('reaper.webp')) as source:
        return source.convert('RGB')

@lru_cache(maxsize=8)
def expression(mouth,blink):
    im=artwork().copy()
    draw=ImageDraw.Draw(im)
    if blink:
        for x,side in ((489,1),(535,-1)):
            draw.polygon([(x-13,304-side*6),(x+13,304+side*6),
                          (x+13,312+side*6),(x-13,312-side*6)],fill='black')
            draw.line((x-10,308-side*5,x+10,308+side*5),fill='#36ff59',width=2)
    if mouth:
        drop=(0,6,13,20)[mouth]
        # Lower the existing bony jaw, keeping the upper teeth and hood stationary.
        jaw=im.crop((496,347,529,366))
        draw.rectangle((496,347,528,365),fill='black')
        im.paste(jaw,(496,347+drop))
        for x in (501,510,519):
            draw.rectangle((x,346,x+3,349),fill='#36ff59')
    return im.resize((N,N),Image.Resampling.LANCZOS)

def portrait(mouth=0,blink=False,glitch=0):
    base=expression(max(0,min(3,int(mouth))),bool(blink))
    if not glitch:return base
    im=base.copy()
    rng=random.Random(glitch)
    for y in (rng.randrange(70,94),rng.randrange(35,220)):
        h=rng.randrange(3,9)
        shift=rng.choice((-9,-5,5,9))
        im.paste((0,0,0),(0,y,N,y+h))
        im.paste(base.crop((0,y,N,y+h)),(shift,y))
    return im

def frame_image(frame,color='#36ff59',pixel=1):
    return frame if pixel==1 else frame.resize((N*pixel,N*pixel),Image.Resampling.NEAREST)

class PixelAvatar:
    def __init__(self,canvas,color='#36ff59',pixel=1,photo_factory=None):
        self.canvas=canvas;self.color=color;self.pixel=pixel
        self.photo_factory=photo_factory or ImageTk.PhotoImage
        self.photo=None;self.item=None
        self.last=None;self.rng=random.Random();self.blink_at=time.monotonic()+self.rng.uniform(3,7);self.blink_until=0
    def render(self,speaking=False,level=0,chirping=False,fallback=False,phase=0,now=None,glitching=False,crt=False,crt_seed=0):
        now=time.monotonic() if now is None else now
        if now>=self.blink_at:
            self.blink_until=now+.14;self.blink_at=now+self.rng.uniform(3,7)
        blink=now<self.blink_until
        if chirping:
            m=1+int(now*16)%3;glitch=1+int(now*25)
        else:
            m=mouth_shape(level) if speaking else 0
            if speaking and fallback:m=1+int(abs(math.sin(phase*3.3))*2.9)
            glitch=1+int(now*25) if glitching else 0
        frame=portrait(m,blink,glitch)
        key=(crt,crt_seed if crt else 0)
        if frame is self.last and key==getattr(self,"last_crt",None):return
        self.last_crt=key
        # Single image item rather than thousands of rectangles each frame.
        photo=self.photo_factory(frame_image(crt_frame(frame,crt_seed) if crt else frame,self.color,self.pixel),master=self.canvas)
        if self.item is None:
            self.item=self.canvas.create_image(0,0,anchor='nw',image=photo,tags='portrait')
        else:self.canvas.itemconfigure(self.item,image=photo)
        self.photo=photo
        self.last=frame
