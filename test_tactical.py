import unittest,struct
from tactical import Tactical,diagnostic
from voice_fx import RobotFX,PROFILES
from ship_alerts import priority

def frame(n=None,p=None,i=None,a=None):
    return {'vehicle':{'state':{'class_name':'ANVL_Arrow','annunciators':n or {},'power':p or {},'flight':{'instruments':i or {}}}},'actor':a or {}}

class TacticalTest(unittest.TestCase):
    def setUp(self):self.t=Tactical()
    def test_threats(self):
        f=frame(n={'misl':'ANNUNCIATOR_STATE_MAJOR_FLASHING','prox':3})
        lines,_=self.t.update(f,{},now=0)
        self.assertEqual(len(lines),1);self.assertEqual(priority(lines[0]),0)
        self.assertEqual(self.t.update(f,{},now=1)[0],[])
        self.t.update(frame(n={'misl':1,'prox':2}),{},now=2)
        self.assertEqual(self.t.update(f,{},now=3)[0],[])
        self.assertEqual(len(self.t.update(f,{},now=21)[0]),1)
    def test_fuel_stock(self):
        on={'powerplants':True}
        self.assertFalse(self.t.update(frame(p=on,i={'hydrogen_fuel':.8,'quantum_fuel':1}),{},now=0)[0])
        low=frame(p=on,i={'hydrogen_fuel':.25,'quantum_fuel':.1})
        self.assertFalse(self.t.update(low,{},now=8)[0])
        lines,_=self.t.update(low,{},now=10)
        self.assertIn('25 percent remaining',lines[0]);self.assertIn('critical',lines[1])
        self.assertFalse(self.t.update(frame(p=on),{},now=11)[0])
        self.assertFalse(self.t.update(frame(p=on,i={'hydrogen_fuel':.24}),{},now=12)[0])
    def test_startup(self):
        self.assertIsNone(self.t.update(frame(p={'powerplants':True}),{},1)[1])
        self.t.update(frame(p={'powerplants':False}),{},1)
        self.assertIsNone(self.t.update(frame(p={'powerplants':True}),{},1,False,10)[1])
        self.assertIn('online',self.t.update(frame(p={'powerplants':True}),{},1,True,11)[1])
        self.assertIsNone(self.t.update(frame(p={'powerplants':True}),{},2)[1])
    def test_oxygen_air(self):
        self.t.update(frame(a={'environment':{'breathable_atmosphere':True}}),{})
        lines,_=self.t.update(frame(a={'environment':{'breathable_atmosphere':False},'vitals':{'oxygen':{'current':10,'max':100}}}),{})
        self.assertEqual(len(lines),2);self.assertIn('critical',lines[0])
        self.assertFalse(self.t.update({}, {})[0])
    def test_disabled(self):self.assertFalse(self.t.update(frame(n={'misl':5}),{'warn_Missile':False})[0])
    def test_diagnostic(self):self.assertIn('H fuel: missing',diagnostic({}))
    def test_audio(self):
        x=struct.pack('<1000h',*([12000,-12000]*500))
        for profile in PROFILES:
            fx=RobotFX(22050,profile);out=fx.process(x)
            self.assertEqual(len(out),len(x));self.assertEqual(out==x,profile=='Original')
            fx=RobotFX(22050,profile);self.assertEqual(out,fx.process(x[:600])+fx.process(x[600:]))
