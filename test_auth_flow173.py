"""Test actual Telemetry.run using synthetic gRPC dependencies, no live game."""
import sys,unittest
from enum import Enum
from types import ModuleType,SimpleNamespace
from unittest.mock import Mock,patch
from core import Telemetry

class Code(Enum):
    UNAUTHENTICATED=1
    PERMISSION_DENIED=2
    RESOURCE_EXHAUSTED=3
    UNAVAILABLE=4

class Error(Exception):
    def __init__(self,code):self.value=code
    def code(self):return self.value

class Flow(unittest.TestCase):
    def simulate(self,stream_error=None,action_error=None):
        t=Telemetry(None);t.schema=Mock(return_value=('/stream',lambda:None,SimpleNamespace(FromString=None)))
        t.action_service=object()
        grpc=ModuleType('grpc');grpc.StatusCode=Code;grpc.RpcError=Error;grpc.FutureTimeoutError=TimeoutError
        ch=Mock();ch.__enter__=Mock(return_value=ch);ch.__exit__=Mock(return_value=False)
        grpc.insecure_channel=Mock(return_value=ch);grpc.channel_ready_future=Mock()
        call=Mock()
        def frames():
            if stream_error:raise Error(stream_error)
            yield object()
            yield object()
        call.__iter__=Mock(side_effect=frames)
        ch.unary_stream.return_value.return_value=call
        def discover(*args):
            t.actions.error_code=action_error
            if not action_error:
                t.actions.names=frozenset(['v_lights']);t.actions.status='API ready: 1 actions'
        t.actions.discover=Mock(side_effect=discover)
        t.stop.wait=Mock(side_effect=lambda _:t.stop.set())
        pb=ModuleType('google.protobuf');pb.json_format=Mock();pb.json_format.MessageToDict.return_value={}
        google=ModuleType('google');google.protobuf=pb
        with patch.dict(sys.modules,{'grpc':grpc,'google':google,'google.protobuf':pb}),patch('telemetry_auth.load_secret',return_value='private-test-passphrase'):
            t.run()
        return t,ch,grpc
    def test_actions_denied_stream_still_processed(self):
        t,ch,grpc=self.simulate(action_error=Code.PERMISSION_DENIED)
        self.assertEqual(t.stream_result,'OK (frame received)')
        self.assertIn('PERMISSION_DENIED',t.action_result)
        self.assertNotIn('private-test-passphrase',t.diagnostic())
        t.actions.discover.assert_called_once()
    def test_stream_rejected_no_actions(self):
        t,ch,grpc=self.simulate(stream_error=Code.UNAUTHENTICATED)
        self.assertIn('Stream UNAUTHENTICATED',t.status)
        t.actions.discover.assert_not_called()
    def test_permission_distinct(self):
        t,ch,grpc=self.simulate(stream_error=Code.PERMISSION_DENIED)
        self.assertIn('service access',t.status)
    def test_rate_limit_distinct(self):
        t,ch,grpc=self.simulate(stream_error=Code.RESOURCE_EXHAUSTED)
        self.assertIn('rate limited',t.status)
    def test_loopback_without_proxy(self):
        t,ch,grpc=self.simulate()
        grpc.insecure_channel.assert_called_once_with('127.0.0.1:2942',options=(('grpc.enable_http_proxy',0),))
        self.assertEqual(ch.unary_stream.return_value.call_args.kwargs['metadata'],(('authorization','Bearer private-test-passphrase'),))
        self.assertEqual(t.action_result,'API ready: 1 actions')
