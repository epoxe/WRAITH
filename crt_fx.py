"""Low-contrast CRT effects; no overlays intercept input."""
import random
from functools import lru_cache
from PIL import Image, ImageDraw, ImageEnhance

class CRTClock:
    def __init__(self, now, rng=None):
        self.rng = rng or random.Random()
        self.next = now + self.rng.uniform(6, 16)
        self.until = 0
        self.seed = 0
    def sample(self, now):
        if now >= self.next:
            self.until = now + self.rng.uniform(.08, .16)
            self.next = now + self.rng.uniform(8, 22)
            self.seed = self.rng.randrange(1, 100000)
        return self.seed if now < self.until else 0

@lru_cache(maxsize=32)
def _scan_mask(size):
    mask = Image.new('L', size, 255)
    draw = ImageDraw.Draw(mask)
    for y in range(1, size[1], 3):
        draw.line((0,y,size[0]-1,y), fill=155)
    return mask

def crt_frame(frame, seed=0):
    out = Image.composite(frame, Image.new('RGB',frame.size), _scan_mask(frame.size))
    if seed:
        rng = random.Random(seed)
        w,h = out.size
        y = rng.randrange(h-5)
        band = out.crop((0,y,w,y+5))
        out.paste((0,0,0),(0,y,w,y+5))
        out.paste(band,(rng.choice((-5,5)),y))
        out = ImageEnhance.Brightness(out).enhance(.78)
    return out
