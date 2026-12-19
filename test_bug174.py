import queue,threading,tempfile,unittest
from pathlib import Path
from unittest.mock import Mock
from app import App
from flight_log import FlightLog
from test_flight_log import frame
from tactical import Tactical
from test_tactical import frame as fuel_frame

class Communications(unittest.TestCase):
    def setUp(self):
        self.a=App.__new__(App);self.a.root=Mock();self.a.events=queue.Queue();self.a.jobs=queue.Queue()
        self.a.stop=threading.Event();self.a.status=Mock();self.a.timer_status=Mock();self.a.timers=[];self.a.append_log=Mock()
    def test_telemetry_exception_keeps_both_loops(self):
        self.a.update_telemetry=Mock(side_effect=NameError('example'))
        self.a.poll_telemetry()
        self.a.root.after.assert_called_with(100,self.a.poll_telemetry)
        self.a.events.put(('log','YOU: test'));self.a.events.put(('log','W.R.A.I.T.H.: acknowledged'))
        self.a.poll()
        self.a.append_log.assert_any_call('YOU: test')
        self.a.append_log.assert_any_call('W.R.A.I.T.H.: acknowledged')
        self.a.root.after.assert_called_with(50,self.a.poll)
    def test_input_logged_before_worker(self):
        self.a.queue_question('hello')
        self.assertEqual(self.a.events.get_nowait(),('log','YOU: hello'))
        self.assertEqual(self.a.jobs.get_nowait(),('ask_logged','hello'))
    def test_broken_event_does_not_block_later_messages(self):
        self.a.append_log.side_effect=[ValueError('bad'),None,None]
        self.a.events.put(('log','bad'));self.a.events.put(('log','good'))
        self.a.poll()
        self.a.append_log.assert_any_call('good')
        self.a.root.after.assert_called_with(50,self.a.poll)

class Fuel(unittest.TestCase):
    def test_powerup_grace_and_real_empty(self):
        t=Tactical();off=fuel_frame(p={'powerplants':False},i={'hydrogen_fuel':0})
        for now in (0,30,60):self.assertFalse(t.update(off,{},now=now)[0])
        on=fuel_frame(p={'powerplants':True},i={'hydrogen_fuel':0})
        for now in (61,65,69,70):self.assertFalse(t.update(on,{},now=now)[0])
        self.assertIn('0 percent',t.update(on,{},now=71)[0][0])
    def test_transient_zero_ignored_and_seat_reset(self):
        t=Tactical();p={'powerplants':True};zero=fuel_frame(p=p,i={'hydrogen_fuel':0});full=fuel_frame(p=p,i={'hydrogen_fuel':.8})
        t.update(full,{},now=0);self.assertFalse(t.update(zero,{},now=8)[0]);self.assertFalse(t.update(full,{},now=9)[0])
        self.assertFalse(t.update(zero,{},now=15)[0]);t.seat_transition();self.assertFalse(t.update(zero,{},now=18)[0])
    def test_missing_power_suppresses_zero(self):
        t=Tactical()
        for now in (0,20,60):self.assertFalse(t.update(fuel_frame(i={'hydrogen_fuel':0}),{},now=now)[0])

class Quantum(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.l=FlightLog(Path(d.name)/'flight.json')
    def test_player_handle_no_frozen_threshold(self):
        x=frame();x['actor']['state']['player_name']='testpilot'
        self.l.update(x,1,now=0)
        self.assertEqual(self.l.threshold(),8.)
        self.assertIn('testpilot',self.l.report())
    def test_unknown_destination_announces_and_updates(self):
        l=self.l;l.update(frame(),1,now=0)
        x=frame(jump=True);q=x['vehicle']['state']['quantum_travel'];q.pop('destination');q.pop('eta_seconds')
        self.assertIsNone(l.update(x,1,now=1));self.assertIn('Quantum transit initiated',l.update(x,1,now=3))
        q.update(destination={'display_name':'ArcCorp'},eta_seconds=30)
        self.assertIn('ArcCorp',l.update(x,1,now=4));self.assertIsNone(l.update(x,1,now=5))
    def test_busy_for_more_than_30_seconds(self):
        l=self.l;l.update(frame(),1,now=0)
        x=frame(jump=True);l.update(x,1,False,now=1);x['vehicle']['state']['quantum_travel']['eta_seconds']=40
        self.assertIn('40 seconds',l.update(x,1,True,now=51))
        self.assertIsNone(l.update(x,1,True,now=52))
    def test_missing_field_does_not_repeat_and_next_jump_works(self):
        l=self.l;l.update(frame(),1,now=0);self.assertIn('Quantum transit',l.update(frame(jump=True),1,now=1))
        x=frame(jump=True);x['vehicle']['state'].pop('quantum_travel')
        self.assertIsNone(l.update(x,1,now=2));self.assertIsNone(l.update(frame(jump=True),1,now=3))
        l.update(frame(),1,now=4);self.assertIn('Quantum transit',l.update(frame(jump=True),1,now=5))
