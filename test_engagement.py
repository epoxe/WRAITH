import unittest
from engagement import Engagement

def frame(bpm=60,hp=100,money=10000):
    return {'actor':{'vitals':{'heart_rate':bpm,'health':{'current':hp,'max':100}},'state':{'uec_balance':money}}}
class EngagementTests(unittest.TestCase):
    def test_stress(self):
        e=Engagement();self.assertIsNone(e.update(frame(140),{},now=0));self.assertIsNone(e.update(frame(140),{},now=7));self.assertEqual(e.update(frame(140),{},now=8)[0],'stress');self.assertIsNone(e.update(frame(140),{},now=90))
    def test_profit(self):
        e=Engagement();e.update(frame(),{},now=0);e.update(frame(money=200000),{},now=1);self.assertIn('190,000',e.update(frame(money=200000),{},now=3)[1])
    def test_recovery(self):
        e=Engagement();e.update(frame(hp=70),{},now=0);self.assertEqual(e.update(frame(),{},now=1)[0],'recovery')
    def test_reconnect(self):
        e=Engagement();e.update(frame(hp=70),{},now=0,connection=1);e.update(frame(money=999999),{},now=1,connection=2);self.assertIsNone(e.update(frame(money=999999),{},now=4,connection=2))
    def test_priority(self):
        e=Engagement();e.update(frame(hp=70),{},now=0);self.assertIsNone(e.update(frame(),{},ready=False,now=1));self.assertEqual(e.update(frame(),{},now=2)[0],'recovery')
    def test_disabled(self):
        e=Engagement();e.update(frame(hp=70),{},now=0);self.assertIsNone(e.update(frame(),{'engage_recovery':False},now=1))
