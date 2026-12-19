import unittest
from tactical import Tactical
from test_tactical import frame

class Cooldown(unittest.TestCase):
    def setUp(self):self.t=Tactical()
    def alert(self,prox,now,connection=1,**n):
        return self.t.update(frame(n=dict(prox=prox,**n)),{},connection,now=now)[0]
    def test_proximity_always_silent(self):
        for now in range(30):
            for prox in (2,3,4,5,6):
                for enabled in (True,False):
                    self.assertEqual(self.t.update(frame(n={'prox':prox}),{'warn_Proximity':enabled},now,now=now)[0],[])
    def test_missile_not_blocked_by_proximity(self):
        self.assertEqual(self.alert(3,0),[])
        self.assertIn('Missile',self.alert(5,1,misl=5)[0])
    def test_missile_reconnect_cooldown(self):
        self.assertTrue(self.alert(5,0,misl=5))
        self.assertEqual(self.alert(5,1,connection=2,misl=5),[])
        self.assertTrue(self.alert(5,20,connection=2,misl=5))
    def test_atmosphere_flapping(self):
        def air(value,now):
            return self.t.update(frame(a={'environment':{'breathable_atmosphere':value}}),{},now=now)[0]
        air(True,0);self.assertTrue(air(False,1))
        air(True,2);self.assertFalse(air(False,3))
        self.assertTrue(air(False,21));self.assertFalse(air(False,50))
    def test_independent_severity_gate_for_fuel(self):
        p={'powerplants':True}
        def fuel(v,now):
            return self.t.update(frame(p=p,i={'hydrogen_fuel':v}),{},now=now)[0]
        fuel(.8,0);fuel(.2,8);self.assertTrue(fuel(.2,10))
        fuel(.8,11);fuel(.2,12);self.assertFalse(fuel(.2,14))
        fuel(.05,15);self.assertTrue(fuel(.05,17)) # escalation allowed

    def test_damage_repeats_suppressed_but_critical_breaks_through(self):
        from ship_alerts import Watch
        from test_ship_alerts import frame as damage
        w=Watch()
        w.update(damage(),0)
        self.assertTrue(w.update(damage(h=.95),1))
        for t in range(2,21):
            self.assertFalse(w.update(damage(h=.95-(t-1)*.01),t))
        self.assertTrue(w.update(damage(h=.74),21))
        self.assertIn('Hull critical',w.update(damage(h=.20),22)[0][1])
