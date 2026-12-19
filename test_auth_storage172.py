import unittest
from unittest.mock import patch,Mock
from types import SimpleNamespace
import telemetry_auth as auth
from app import App
import queue

class StorageTests(unittest.TestCase):
    def setUp(self):
        self.session=auth._session_secret
        auth._session_secret=None
    def tearDown(self):auth._session_secret=self.session

    def test_storage_failure_still_uses_session(self):
        with patch.object(auth,'save_secret',side_effect=auth.CredentialStorageError('Windows error 1312')),patch.object(auth,'_read_persistent',return_value='old-passphrase'):
            persisted,error=auth.save_for_connection('  new-test-word  ')
            self.assertFalse(persisted)
            self.assertEqual(auth.load_secret(),'new-test-word')
            self.assertEqual(auth.metadata(auth.load_secret()),(('authorization','Bearer new-test-word'),))
            self.assertNotIn('new-test-word',error)
    def test_success_and_readback(self):
        with patch.object(auth,'save_secret') as store,patch.object(auth,'_read_persistent',return_value='test-word'):
            self.assertEqual(auth.save_for_connection('test-word'),(True,''))
            store.assert_called_once_with('test-word')
    def test_failed_readback_does_not_claim_persistence(self):
        with patch.object(auth,'save_secret'),patch.object(auth,'_read_persistent',return_value='old'):
            self.assertFalse(auth.save_for_connection('new')[0])
            self.assertEqual(auth.load_secret(),'new')
    def test_native_write_fallback(self):
        with patch.dict('sys.modules',{'win32cred':None}),patch.object(auth,'_native_write') as native:
            auth.save_secret('test-word')
            native.assert_called_once_with('test-word')
    def test_native_read_fallback(self):
        with patch.dict('sys.modules',{'win32cred':None}),patch.object(auth,'_native_read',return_value='test-word'):
            self.assertEqual(auth.load_secret(),'test-word')
    def test_invalid_input_preserves_prior_session(self):
        auth._session_secret='previous'
        with self.assertRaises(ValueError):auth.save_for_connection('bad\ninput')
        self.assertEqual(auth.load_secret(),'previous')
    def test_ui_session_fallback_reconnects_without_leaking_secret(self):
        app=App.__new__(App);app.passphrase_entry=Mock();app.passphrase_entry.get.return_value='test-secret'
        app.cfg={};app.events=queue.Queue();app.telemetry=Mock()
        with patch.object(auth,'save_for_connection',return_value=(False,'Windows error 1312')),patch('app.messagebox.showwarning') as warning:
            app.save_auth()
        app.telemetry.refresh_auth.assert_called_once()
        warning.assert_called_once()
        self.assertNotIn('test-secret',str(warning.call_args))
        self.assertNotIn('test-secret',str(app.events.get()))
        self.assertNotIn('test-secret',str(app.cfg))
    def test_blank_without_saved_credential(self):
        app=App.__new__(App);app.passphrase_entry=Mock();app.passphrase_entry.get.return_value=''
        app.telemetry=Mock()
        with patch.object(auth,'load_secret',return_value=''),patch('app.messagebox.showwarning') as warning:
            app.save_auth()
        app.telemetry.refresh_auth.assert_not_called();warning.assert_called_once()
