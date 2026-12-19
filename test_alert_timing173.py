import unittest
from sdk_events import Awareness
from flight_events import Flight
from test_flight_events import data
from situational import Advisory
from unittest.mock import Mock
class Timing(unittest.TestCase):
 def test_server(self):
  a=Awareness(); f={'game':{'debug':{'server':{'fps':5}}}}
  self.assertIsNone(a.update(f,[],1,now=0)); self.assertIn('Server',a.update(f,[],1,now=15)); a.update({},[],2,now=20); a.update(f,[],2,now=21); self.assertIsNone(a.update(f,[],2,now=3600)); self.assertIn('Server',a.update(f,[],2,now=3615))
 def test_descent(self):
  a=Advisory(); f={'actor':{'state':{'crew_role':'ACTOR_CREW_ROLE_PILOT'}},'vehicle':{'state':{'flight':{'instruments':{'altitude':100,'radar_altitude':50,'vertical_speed_indicator':-20}}}}}
  self.assertIn('descent',a.update(f,1,True,now=0)); self.assertIsNone(a.update(f,2,True,now=900)); self.assertIn('descent',a.update(f,2,True,now=1080))
 def test_pull_after_busy(self):
  f=Flight(Mock(random=lambda:1,choice=lambda opts:opts[0]),threshold=lambda:6); d=data(7); d['vehicle']['state']['shields']={'level':0}; f.update(d,False,now=0); f.update(d,False,now=.5); self.assertEqual(f.update(data(1),True,now=2)[0],'pull')
