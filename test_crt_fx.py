import unittest, random
from PIL import Image
from crt_fx import CRTClock, crt_frame

class CRTTests(unittest.TestCase):
    def test_clock(self):
        clock=CRTClock(0,random.Random(1))
        self.assertEqual(clock.sample(0),0)
        t=clock.next
        self.assertGreater(clock.sample(t),0)
        self.assertEqual(clock.sample(t+.2),0)
    def test_frame(self):
        source=Image.new('RGB',(256,256),(0,255,0))
        out=crt_frame(source)
        self.assertEqual(out.size,source.size)
        self.assertLess(out.getpixel((0,1))[1],255)
        self.assertEqual(source.getpixel((0,1))[1],255)
        self.assertNotEqual(crt_frame(source,7).tobytes(),out.tobytes())
