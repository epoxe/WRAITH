import unittest,tempfile
from pathlib import Path
from flight_log import FlightLog
from flight_events import Flight
from unittest.mock import Mock

def frame(g=1,speed=100,crime=0,done=0,jump=False,model='ANVL_Arrow',loc='Levski'):
    return {'actor':{'state':{'crew_role':'ACTOR_CREW_ROLE_PILOT','crime_stat':crime,'location':{'hierarchy':[{'display_name':loc}],'jurisdiction':{'display_name':'Nyx'}},'tracked_contract':{'details':{'contract_id':'a','title':'Delivery','objectives_completed':done,'objectives_total':2}}}},'vehicle':{'state':{'type':'VEHICLE_TYPE_SPACESHIP','class_name':model,'flight':{'state':{'is_landed':False},'instruments':{'speed':speed,'g_meter':{'current':g}}},'quantum_travel':{'state':4 if jump else 2,'destination':{'display_name':'ArcCorp'},'eta_seconds':90}}}}
class LogTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.path=Path(self.tmp.name)/'log.json';self.log=FlightLog(self.path)
    def test_stats(self):
        l=self.log;l.update(frame(g=12),1,now=0);l.update(frame(g=14,speed=200),1,now=.5);l.update(frame(g=-15),1,now=1);l.update(frame(),1,now=1.5);l.save();r=FlightLog(self.path);self.assertEqual(r.threshold(),13.5);self.assertEqual(r.data['ships']['ANVL_Arrow']['flight'],1.5);self.assertEqual(r.data['ships']['ANVL_Arrow']['speed'],200);self.assertEqual(r.data['ships']['ANVL_Arrow']['negative'],-15)
    def test_events(self):
        l=self.log;self.assertIn('Nyx',l.update(frame(),1,now=0));self.assertIn('ArcCorp',l.update(frame(jump=True),1,now=1));self.assertIn('CrimeStat increased',l.update(frame(jump=True,crime=3),1,now=2));self.assertIn('CrimeStat cleared',l.update(frame(crime=0),1,now=3));self.assertIn('All tracked objectives',l.update(frame(done=2),1,now=4));self.assertIsNone(l.update(frame(done=2),1,now=5));self.assertIn('Levski',l.location())
    def test_reconnect(self):
        l=self.log;l.update(frame(crime=3),1,now=0);l.update({},1,now=20);self.assertIn('Last known',l.location());self.assertNotIn('CrimeStat',l.update(frame(crime=0),2,now=21));self.assertEqual(l.data['ships']['ANVL_Arrow']['flight'],0)
    def test_adaptive(self):
        f=Flight(Mock(random=lambda:0,choice=lambda opts:opts[0]),threshold=lambda:10.8);f.update(frame(g=8),now=0);self.assertIsNone(f.update(frame(g=8),now=.5));f.update(frame(g=12),now=1);self.assertEqual(f.update(frame(g=12),now=1.5)[0],'pull')
    def test_abandon(self):
        l=self.log;l.update(frame(done=1),1,now=0);x=frame();x['actor']['state'].pop('tracked_contract');self.assertIsNone(l.update(x,1,now=1))
