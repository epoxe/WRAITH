import unittest, math, struct, random
from voice_fx import VoiceFX, pitch_ratio

def tone(seconds,rate=8000,frequency=220):
    return b''.join(struct.pack('<h',round(9000*math.sin(2*math.pi*frequency*i/rate))) for i in range(round(seconds*rate)))

def frequency(pcm,rate):
    samples=[v[0] for v in struct.iter_unpack('<h',pcm)]
    return sum(a<=0<b for a,b in zip(samples,samples[1:]))*rate/len(samples)

class VoiceFXTests(unittest.TestCase):
    def test_deeper_pitch(self):
        pcm=tone(1)
        for mode in ('Normal','Deep','Very deep'):
            out=b''.join(chunk for chunk,_ in VoiceFX().blocks(pcm,8000,mode,False))
            self.assertAlmostEqual(frequency(out,8000),220*pitch_ratio(mode),delta=2)
            self.assertAlmostEqual(len(out),len(pcm)/pitch_ratio(mode),delta=4)
    def test_faults_bounded_and_rare(self):
        fx=VoiceFX(random.Random(42))
        blocks=list(fx.blocks(tone(24),8000))
        groups=[]
        for _,active in blocks:
            if active:
                if not groups or last==False:groups.append(0)
                groups[-1]+=1
            last=active
        self.assertGreaterEqual(len(groups),1)
        self.assertLessEqual(len(groups),4)
        self.assertTrue(all(6<=n<=12 for n in groups))
    def test_silence_does_not_trigger(self):
        fx=VoiceFX(random.Random(1));fx.wait=0
        blocks=list(fx.blocks(bytes(16000),8000))
        self.assertFalse(any(active for _,active in blocks))
        self.assertTrue(all(not any(chunk) for chunk,_ in blocks))
    def test_toggle(self):
        fx=VoiceFX(random.Random(1));fx.wait=0
        self.assertFalse(any(a for _,a in fx.blocks(tone(1),8000,glitches=False)))
        self.assertTrue(any(a for _,a in fx.blocks(tone(1),8000,glitches=True)))
    def test_persistent_timer(self):
        fx=VoiceFX(random.Random(1));fx.wait=1.1
        self.assertFalse(any(a for _,a in fx.blocks(tone(.5),8000,'Normal')))
        self.assertTrue(any(a for _,a in fx.blocks(tone(1),8000,'Normal')))
    def test_bounds(self):
        fx=VoiceFX();self.assertEqual(list(fx.blocks(b'',8000)),[])
        with self.assertRaises(ValueError):list(fx.blocks(b'x',8000))
