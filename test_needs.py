import unittest
from ship_alerts import Needs

class TestNeeds(unittest.TestCase):
    def setUp(self):self.monitor=Needs()
    def check(self,h=100,t=100,ready=True,**config):
        return self.monitor.update({'actor':{'vitals':{'hunger':{'current':h,'max':100},'thirst':{'current':t,'max':100}}}},config,ready)
    def test_recovery(self):
        self.assertIsNone(self.check(75,75))
        self.assertIn('eat',self.check(74.99))
        self.assertIsNone(self.check(60))
        self.assertIsNone(self.check(75))
        self.assertIn('eat',self.check(0))
    def test_combined(self):
        self.assertIn('Both',self.check(50,70))
        self.assertIsNone(self.check(50,80))
        self.assertIn('water',self.check(50,70))
    def test_wait(self):
        self.assertIsNone(self.check(50,60,False))
        self.assertIn('water',self.check(90,60))
    def test_missing(self):
        self.assertIsNone(self.check(None,float('nan')))
        self.check(20)
        self.assertIsNone(self.monitor.update({}, {}, True))
        self.assertIsNone(self.check(10))
    def test_settings(self):
        self.assertIn('water',self.check(50,50,warn_Hunger=False))
        self.assertIn('eat',self.check(50,50))
