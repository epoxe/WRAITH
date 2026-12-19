import unittest,tempfile
from pathlib import Path
from autonomy import Autonomy
from test_flight_log import frame
class AutonomyTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.path=Path(self.tmp.name)/'episodes.json';self.a=Autonomy(self.path)
    def test_modes(self):
        a=self.a;a.update(frame(),1,{},now=0);self.assertEqual(a.mode,'Routine flight');a.update(frame(jump=True),1,{},now=1);self.assertEqual(a.mode,'Quantum travel');a.update(frame(),1,{},combat=True,now=2);self.assertEqual(a.mode,'Combat');a.update({},1,{},now=3);self.assertEqual(a.mode,'Offline')
    def test_memory_persistence(self):
        a=self.a;x=frame();x['actor']['state']['uec_balance']=500000;a.update(x,1,{},now=0);x['actor']['state']['uec_balance']=100000;a.update(x,1,{},now=1);a.save();self.assertTrue(any(e['kind']=='Large balance decrease' for e in Autonomy(self.path).events))
    def test_reconnect_no_false_loss(self):
        a=self.a;x=frame();x['actor']['state']['uec_balance']=500000;a.update(x,1,{},now=0);x['actor']['state']['uec_balance']=100000;a.update(x,2,{},now=1);self.assertFalse(any(e['kind']=='Large balance decrease' for e in a.events))
    def test_oxygen_prediction(self):
        a=self.a;lines=[]
        for t in range(20):
            x=frame();x['actor']['vitals']={'oxygen':{'current':100-t,'max':100}};r=a.update(x,1,{},now=t)
            if r:lines.append(r[1])
        self.assertFalse(any('oxygen' in line for line in lines))
    def test_missing_and_refill(self):
        a=self.a
        for t in range(20):
            x=frame();x['actor']['vitals']={'oxygen':{'current':100-t if t<9 else 100,'max':100}} if t!=8 else {};self.assertIsNone(a.update(x,1,{},now=t))
    def test_records_and_mission(self):
        a=self.a;a.update(frame(speed=200,g=9),1,{},now=0);a.update(frame(speed=300,g=10,done=2),1,{},now=1);a.save();b=Autonomy(self.path);self.assertEqual(b.records['speed'],300);self.assertTrue(any(e['kind']=='Mission objectives' for e in b.events))
    def test_opt_out(self):
        a=self.a;a.update(frame(),1,{'episodic_memory':False},now=0);self.assertEqual(a.events,[])
    def test_medical_hysteresis(self):
        a=self.a
        for t,h in [(0,25),(1,45),(2,35),(3,45),(4,45),(5,45),(6,45),(7,45),(8,45)]:
            x=frame();x['actor']['vitals']={'health':{'current':h,'max':100},'oxygen':{'current':100,'max':100}};a.update(x,1,{},now=t)
            self.assertEqual(a.mode,'Medical emergency' if t<8 else 'Routine flight')
    def test_reconnect_observation_dedup(self):
        a=self.a;a.update(frame(),1,{},now=0);a.update({},1,{},now=1);a.update(frame(),2,{},now=2)
        self.assertEqual(len([e for e in a.events if e['kind']=='Location observed']),1)
        self.assertEqual(len([e for e in a.events if e['kind']=='Ship observed']),1)
    def test_refill_resets_trend(self):
        a=self.a
        for t in range(12):a.trend('oxygen',1-t*.02,t)
        self.assertIsNone(a.trend('oxygen',1,12));self.assertEqual(len(a.series['oxygen']),1)
    def test_quantum_resets_fuel_trends(self):
        a=self.a
        for t in range(12):
            x=frame();x['vehicle']['state']['flight']['instruments']['hydrogen_fuel']=1-t*.01;a.update(x,1,{},now=t)
        self.assertIn('hydrogen',a.series);a.update(frame(jump=True),1,{},now=12);self.assertNotIn('hydrogen',a.series)
    def test_memory_invalid_entries(self):
        self.path.write_text('[null,42,{"kind":"Flight record","detail":"test","time":1,"value":8}]');a=Autonomy(self.path);self.assertEqual(a.records,{})
    def test_pending_recall_cancel_on_departure(self):
        import time
        a=self.a;a.record('Critical health','Pilot health fell to 10%.','Levski','ANVL_Arrow');a.events[-1]['time']=int(time.time())-7200
        a.update(frame(loc='Other',model='Other'),1,{},ready=False,now=0);a.update(frame(),1,{},ready=False,now=1);self.assertIsNotNone(a.pending)
        a.update(frame(loc='Elsewhere',model='Other'),1,{},ready=False,now=2);self.assertIsNone(a.pending)
