import unittest, threading, time
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
import grpc
from google.protobuf.message_factory import GetMessageClass
from core import Telemetry
class Transport(unittest.TestCase):
    def test_authenticated_stream_and_stall(self):
        t=Telemetry(None);path,req,resp=t.schema();svc=t.action_service
        seen=[]; connected=threading.Event(); stalled=threading.Event()
        def check(ctx):
            self.assertIn(('authorization','Bearer test-secret'),list(ctx.invocation_metadata()))
        def listing(request,ctx):
            check(ctx);seen.append('list');return GetMessageClass(svc.methods_by_name['ListTriggerableActions'].output_type)()
        def stream(request,ctx):
            check(ctx);seen.append('stream');m=resp();m.header.sequence=1;yield m;connected.set()
            while ctx.is_active():time.sleep(.05)
            stalled.set()
        server=grpc.server(ThreadPoolExecutor(max_workers=4));server.add_generic_rpc_handlers((grpc.method_handlers_generic_handler(svc.full_name,{'ListTriggerableActions':grpc.unary_unary_rpc_method_handler(listing,request_deserializer=GetMessageClass(svc.methods_by_name['ListTriggerableActions'].input_type).FromString,response_serializer=lambda m:m.SerializeToString()),'TelemetryStream':grpc.unary_stream_rpc_method_handler(stream,request_deserializer=req.FromString,response_serializer=lambda m:m.SerializeToString())}),));port=server.add_insecure_port('127.0.0.1:0');server.start();real=grpc.insecure_channel
        try:
            with patch('telemetry_auth.load_secret',return_value='test-secret'),patch('grpc.insecure_channel',side_effect=lambda *args,**kwargs:real(f'127.0.0.1:{port}')):
                worker=threading.Thread(target=t.run,daemon=True);worker.start();self.assertTrue(connected.wait(4));self.assertTrue(stalled.wait(8));self.assertEqual(seen[:2],['stream','list']);t.stop.set();t.refresh_auth();worker.join(4)
        finally:t.stop.set();server.stop(0).wait()
