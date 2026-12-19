import unittest
from voice_activation import wake_command
class VoiceTests(unittest.TestCase):
    def test_wake_inline(self):self.assertEqual(wake_command('Hey Wraith, status report',['wraith'],10),('status report',0))
    def test_wake_then_command(self):
        cmd,deadline=wake_command('Computer',['computer'],10)
        self.assertIsNone(cmd);self.assertEqual(deadline,20)
        self.assertEqual(wake_command('status report',['computer'],15,deadline),('status report',0))
    def test_expired(self):self.assertEqual(wake_command('status report',['computer'],21,20),(None,0))
    def test_background(self):self.assertEqual(wake_command('my computer is broken',['computer'],10),(None,0))
    def test_alias(self):self.assertEqual(wake_command('wrath status report',['wraith','wrath'],10),('status report',0))
