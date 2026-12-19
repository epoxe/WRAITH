import unittest, random
from existential import Drift, THOUGHTS
class TestDrift(unittest.TestCase):
    def setUp(self):self.d=Drift(random.Random(4))
    def tick(self,t,j=False,ready=True,activity=False,online=True,enabled=True,conn=1):return self.d.update(t,conn,online,j,ready,activity,enabled)
    def test_quantum(self):
        self.assertIsNone(self.tick(0,True));self.assertIsNone(self.tick(7,True));self.assertIn(self.tick(19,True),THOUGHTS);self.assertIsNone(self.tick(200,True))
    def test_short_jump(self):
        self.tick(0,True);self.tick(4);self.assertIsNone(self.tick(30))
    def test_idle(self):
        self.tick(0);self.assertIsNone(self.tick(479));self.assertIn(self.tick(721),THOUGHTS)
    def test_activity(self):
        self.tick(0);self.tick(470,activity=True);self.assertIsNone(self.tick(721));self.assertIn(self.tick(1191),THOUGHTS)
    def test_busy(self):
        self.tick(0,True);self.assertIsNone(self.tick(20,True,False));self.assertIn(self.tick(25,True),THOUGHTS)
    def test_offline_disabled(self):
        self.tick(0,True);self.assertIsNone(self.tick(20,True,online=False));self.assertIsNone(self.tick(30,True,enabled=False))
    def test_cooldown(self):
        self.tick(0,True);self.tick(20,True);self.tick(30);self.tick(40,True);self.assertIsNone(self.tick(60,True));self.assertIn(self.tick(201,True),THOUGHTS)
    def test_no_repeat(self):
        self.tick(0);seen=[self.tick(800*i) for i in range(1,len(THOUGHTS)+1)];self.assertEqual(set(seen),set(THOUGHTS));self.assertNotEqual(seen[-1],self.tick(800*(len(THOUGHTS)+1)))
