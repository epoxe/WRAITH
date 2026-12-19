import unittest,tempfile
from pathlib import Path
from core import Telemetry
from sdk_events import Awareness
from google.protobuf.json_format import MessageToDict
class SDKTests(unittest.TestCase):
 def test_descriptor(self):
  t=Telemetry(Path('sc_official_5_0.desc')); path,req,resp=t.schema(); self.assertFalse(t.missing_fields); self.assertTrue(path.endswith('/TelemetryStream')); self.assertIn('hold_ms',t.action_service.methods_by_name['TriggerGameAction'].input_type.fields_by_name)
  m=resp();m.header.sequence=1;m.events.events.add(type=6);m.actor.state.player_name='Captain';t.accept(MessageToDict(m,preserving_proto_field_name=True));t.accept(MessageToDict(m,preserving_proto_field_name=True));self.assertEqual(len(t.drain_events()),1);self.assertEqual(t.snapshot()['actor']['state']['player_name'],'Captain')
 def test_events(self):
  a=Awareness(); f={'game':{'state':'GAME_STATE_IN_GAME'}};self.assertIn('incapacitated',a.update(f,[{'type':'GAME_EVENT_TYPE_ACTOR_DOWNED'}],1));self.assertTrue(a.downed);self.assertIn('Welcome',a.update(f,[{'type':'GAME_EVENT_TYPE_ACTOR_RESPAWN'}],1));self.assertFalse(a.downed)
 def test_server(self):
  a=Awareness();f={'game':{'debug':{'server':{'fps':5}}}};self.assertIsNone(a.update(f,[],1,now=0));self.assertIn('Server performance',a.update(f,[],1,now=16))
 def test_deadline(self):
  a=Awareness();f={'header':{'game_time_unix_ms':'1000'},'actor':{'state':{'tracked_contract':{'details':{'ends_at_unix_ms':'31000','contract_id':'a'}}}}};self.assertIn('30 seconds',a.update(f,[],1));self.assertIsNone(a.update(f,[],1))
