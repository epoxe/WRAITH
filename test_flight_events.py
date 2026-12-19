from flight_events import *
from unittest.mock import Mock
import unittest
def data(g=1,name='MISC_Prospector_123'):
    return {'vehicle':{'state':{'name':name,'flight':{'instruments':{'g_meter':{'current':g}}}}},'actor':{'vitals':{'heart_rate':92.1,'health':{'current':80,'max':100}}}}
class FlightTests(unittest.TestCase):
    def setUp(self):
        self.f=Flight(Mock(random=lambda:0,choice=lambda opts:opts[0]))
    def test_panel(self):
        self.assertEqual(panel(data(-6.24))[2:5],('80%','92 BPM','-6.2 G'))
        self.assertEqual(panel({}),('—',)*6)
    def test_high(self):
        f=self.f
        self.assertIsNone(f.update(data(7),now=0))
        self.assertEqual(f.update(data(7),now=.5)[0],'pull')
        self.assertTrue(f.high)
        self.assertIsNone(f.update(data(6),now=2))
        self.assertIsNone(f.update(data(6),now=95))
        self.assertEqual(f.peak,7)
        f.update(data(2),now=96)
        self.assertFalse(f.high)
    def test_new_ship(self):
        f=self.f;f.update(data(),now=0)
        self.assertIn('Prospector',f.update(data(),now=2)[1])
        f.update({},now=4);f.update(data(),now=100)
        self.assertIsNone(f.update(data(),now=102))
        f.update(data(name='RSI_Polaris_4'),now=104)
        self.assertIn('Polaris',f.update(data(name='RSI_Polaris_4'),now=106)[1])
    def test_damage(self):
        self.f.update(data(9),now=0)
        self.assertIsNone(self.f.update(data(9),danger=True,now=.5))
        self.assertIsNone(self.f.update(data(9),now=1))
    def test_spike(self):
        self.f.update(data(8),now=0);self.f.update(data(1),now=.1)
        self.assertFalse(self.f.high)
    def test_cooldown(self):
        self.f.update(data(),now=0);self.f.update(data(),now=2)
        self.f.update(data(-7),now=7)
        self.assertIsNone(self.f.update(data(-8),now=8))
        self.assertTrue(self.f.high)
    def test_no_data(self):
        self.f.update(data(6),now=0);self.f.update(data(7),now=1)
        self.f.update({},now=2);self.assertFalse(self.f.high)
