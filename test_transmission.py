import unittest,struct,math
from voice_fx import TransmissionFX,transmission_cue,CombatVoice

class TransmissionTests(unittest.TestCase):
    def setUp(self):self.pcm=struct.pack('<400h',*(round(15000*math.sin(i*.19)) for i in range(400)))
    def test_original(self):self.assertEqual(TransmissionFX(20000,'Original',combat=True).process(self.pcm,True),self.pcm)
    def test_layer_and_combat(self):
        a=TransmissionFX(20000,'Tactical',layer=False).process(self.pcm)
        b=TransmissionFX(20000,'Tactical').process(self.pcm)
        c=TransmissionFX(20000,'Tactical',combat=True).process(self.pcm)
        self.assertEqual(len(a),len(b));self.assertEqual(len(b),len(c));self.assertNotEqual(a,b);self.assertNotEqual(b,c)
    def test_stutter_length(self):
        a=TransmissionFX(20000,'Tactical');b=TransmissionFX(20000,'Tactical',stutter=False)
        for fx in (a,b):fx.process(self.pcm)
        silence=bytes(len(self.pcm));x=a.process(silence,True);y=b.process(silence,True)
        self.assertEqual(len(x),len(silence));self.assertNotEqual(x,y)
    def test_cues(self):
        cues=[transmission_cue(20000,k) for k in ('open','close','alert')]
        self.assertEqual(len(set(cues)),3)
        self.assertTrue(all(0<len(x)<=10000 for x in cues))
    def test_combat(self):
        c=CombatVoice();f={'vehicle':{'state':{'class_name':'Arrow','annunciators':{'hit':5}}}}
        self.assertTrue(c.update(f,[],1,10));f['vehicle']['state']['annunciators']={}
        self.assertTrue(c.update(f,[],1,20));self.assertFalse(c.update(f,[],1,36))
        self.assertTrue(c.update(f,['damage'],1,40));self.assertFalse(c.update(f,[],2,41))
    def test_missing(self):
        c=CombatVoice();self.assertFalse(c.update({},[],1,100))
