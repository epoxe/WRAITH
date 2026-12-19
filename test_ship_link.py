import unittest
from core import Telemetry
from flight_events import link_status,diagnose
from unittest.mock import patch
class Link(unittest.TestCase):
    def setUp(self):
        self.t=Telemetry(None)
        self.ship={'vehicle':{'state':{'health':.7,'shields':{'level':0}}}}
    def test_actor(self):
        self.assertEqual(link_status({'actor':{}}),'LIVE | PILOT ONLY')
    def test_partial(self):
        self.assertIn('PARTIAL',link_status({'vehicle':{'state':{'name':'A'}}}))
    def test_zero(self):
        self.assertIn('Shields 0%',diagnose(self.ship,self.t))
    def test_other_update(self):
        with patch('core.time.monotonic',side_effect=[1,2,3,4.1]):
            self.t.accept(self.ship)
            self.t.accept({'vehicle':{'events':[1]}})
            self.assertEqual(self.t.snapshot(),self.ship)
            self.assertFalse(self.t.snapshot())
    def test_exit(self):
        self.t.accept(self.ship)
        self.t.accept({'vehicle':{}})
        self.assertIn('NO SHIP STATE',link_status(self.t.snapshot()))
