import unittest,sys
from unittest.mock import Mock,patch
from types import SimpleNamespace
from telemetry_auth import metadata,save_secret,load_secret,TARGET
from hybrid import route
from ship_alerts import shield_faces,Watch
class AuthTests(unittest.TestCase):
    def test_metadata(self):
        self.assertEqual(metadata('abc'),(('authorization','Bearer abc'),))
        self.assertEqual(metadata('abc','authorization',True),(('authorization','Bearer abc'),))
    def test_invalid(self):
        for secret,header in [('abc\n','passphrase'),('abc','bad header'),('','passphrase')]:
            with self.assertRaises(ValueError):metadata(secret,header)
    def test_credential_roundtrip(self):
        api=Mock(CRED_TYPE_GENERIC=1,CRED_PERSIST_LOCAL_MACHINE=2)
        with patch.dict(sys.modules,win32cred=api):
            save_secret('abc');d=api.CredWrite.call_args.args[0]
            self.assertEqual(d['TargetName'],TARGET);api.CredRead.return_value=d
            self.assertEqual(load_secret(),'abc')
    def test_no_auth_no_commands(self):
        t=SimpleNamespace(authenticated=False,actions=Mock())
        driver=Mock();self.assertFalse(route('toggle lights','toggle lights',{},True,lambda:True,driver,t)[0]);driver.assert_not_called()
    def test_faces(self):
        frame=lambda v:{'vehicle':{'state':{'name':'ship','shields':{'level':.8,'faces':[v,1]}}}}
        self.assertEqual(shield_faces(frame(0)),{'Shield face front':0,'Shield face back':1})
        w=Watch();w.update(frame(1),1);self.assertIn(('Shields','Shield face front depleted.'),w.update(frame(0),2))
