import unittest, time
from types import SimpleNamespace
from unittest.mock import Mock, patch
from plan import challenge, callback_values, collect, Plan, PERMISSION

def ev(t,delta=''): return SimpleNamespace(type=t,delta=delta)
class PlanTests(unittest.TestCase):
    def test_pkce(self):
        self.assertEqual(challenge('dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk'),'E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM')
    def test_callback(self):
        self.assertEqual(callback_values('/auth/callback?state=abc&code=123&client_id=oaiapp_x','abc'),('123','oaiapp_x'))
        self.assertIsNone(callback_values('/auth/callback?state=wrong&code=123','abc'))
        self.assertIsNone(callback_values('/auth/callback?state=abc&state=abc&code=123','abc'))
        with self.assertRaises(RuntimeError): callback_values('/auth/callback?state=abc&error=access_denied','abc')
    def test_stream(self):
        self.assertEqual(collect([ev('response.output_text.delta','hi'),ev('response.completed')]),'hi')
        for events in ([ev('response.output_text.delta','hi')],[ev('response.output_text.delta','hi'),ev('response.failed')],[ev('response.completed')]):
            with self.assertRaises(RuntimeError): collect(events)
    def test_permission(self):
        import threading
        p=Plan.__new__(Plan);p.lock=threading.RLock();p.data={'access_token':'not-real','scope':'openid','expiry':time.time()+300};
        with self.assertRaises(RuntimeError): p.access()
        p.data['scope']=PERMISSION;self.assertEqual(p.access(),'not-real')
    def test_refresh_preserves_grant(self):
        import threading
        p=Plan.__new__(Plan);p.lock=threading.RLock();p.save=Mock();p.data={'access_token':'old','refresh_token':'old-refresh','scope':PERMISSION,'expiry':0,'client_id':'oaiapp_test'}
        p.token_request=Mock(return_value={'access_token':'new','refresh_token':'new-refresh','expires_in':3600})
        self.assertEqual(p.access(),'new');self.assertEqual(p.data['refresh_token'],'new-refresh');p.save.assert_called_once()
    def test_new_grant_does_not_inherit_old_scope(self):
        p=Plan.__new__(Plan);p.save=Mock();p.data={'scope':PERMISSION,'refresh_token':'old'};p.accept({'access_token':'new','expires_in':3600},initial=True);self.assertEqual(p.data['scope'],'');self.assertEqual(p.data['refresh_token'],'')
if __name__=='__main__': unittest.main()
