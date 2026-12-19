import unittest
from unittest.mock import Mock,patch
from types import SimpleNamespace
import grpc
from core import Telemetry

class RequiredAuth(unittest.TestCase):
    def simulate(self,secret='abc',reject=False):
        t=Telemetry(None);t.schema=Mock(return_value=('/stream',lambda:None,SimpleNamespace(FromString=None)))
        channel=Mock();channel.__enter__=Mock(return_value=channel);channel.__exit__=Mock(return_value=False)
        call=Mock();call.__iter__=Mock(return_value=iter([object()]));channel.unary_stream.return_value.return_value=call
        t.action_service=object();t.actions.discover=Mock(side_effect=lambda *args:setattr(t.actions,'error_code',grpc.StatusCode.UNAUTHENTICATED if reject else None))
        t.stop.wait=Mock(side_effect=lambda _:t.stop.set());t.accept=lambda _:t.stop.set()
        with patch('grpc.insecure_channel',return_value=channel) as connect,patch('grpc.channel_ready_future'),patch('google.protobuf.json_format.MessageToDict',return_value={}),patch('telemetry_auth.load_secret',return_value=secret):
            t.run()
        return t,channel,connect
    def test_required(self):
        t,ch,connect=self.simulate();auth=(('authorization','Bearer abc'),)
        self.assertEqual(t.actions.discover.call_args.args[2],auth)
        self.assertEqual(ch.unary_stream.return_value.call_args.kwargs['metadata'],auth)
    def test_missing(self):
        t,ch,connect=self.simulate('');connect.assert_not_called()
    def test_action_rejected_does_not_block_stream(self):
        t,ch,connect=self.simulate(reject=True);ch.unary_stream.return_value.assert_called_once();self.assertIn('UNAUTHENTICATED',t.action_result)
    def test_revision_zero(self):
        t=Telemetry(None)
        def frame(c):return {'actor':{'state':{'tracked_contract':c}}}
        t.accept(frame({'details':{'title':'test'}}));t.accept(frame({}));self.assertEqual(t.snapshot()['actor']['state']['tracked_contract']['details']['title'],'test')
        t.accept(frame({'revision':1}));self.assertNotIn('details',t.snapshot()['actor']['state']['tracked_contract'])
