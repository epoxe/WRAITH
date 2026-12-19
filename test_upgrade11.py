import unittest,threading,tempfile,queue,time
from pathlib import Path
from unittest.mock import Mock,MagicMock,patch
from app import App
from captain_db import CaptainDB
from core import DEFAULT
from upgrades import match,diagnostics,windows_speech
from neural_voice import NeuralVoice
from voice_fx import VoiceFX
class Upgrades(unittest.TestCase):
    def test_variants(self):
        for phrase,target in [('Could you contact the tower?','request landing'),('please put the gear down','toggle landing gear'),('switch to s c m mode','switch master mode'),('open the star map please','open star map')]:
            self.assertEqual(match(phrase,DEFAULT['bindings'],{}),(target,None))
    def test_uncertain(self):
        for phrase in ['do not contact ATC','why contact atc','gear up or gear down','contact atc then gear down','what is nav mode']:
            self.assertIsNone(match(phrase,DEFAULT['bindings'],{})[0])
        self.assertEqual(match('toggl landing gear',DEFAULT['bindings'],{}),('toggle landing gear',None))
    def test_custom(self):
        self.assertEqual(match('please raise shields',{'shield power':'f8'},{'shield power':['raise shields']}),('shield power',None))
    def test_memory(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'db'
            a=App.__new__(App);a.db=CaptainDB(p);a.events=queue.Queue();a.plan=None
            a.handle('My favorite ship is the Polaris')
            a.handle('Actually, change that to the Galaxy')
            a.db=CaptainDB(p)
            self.assertIn('Galaxy',a.handle('What is my favorite ship?'))
            self.assertEqual(len(a.db.rows()),1)
            a.handle('Forget what I said about my favorite ship')
            self.assertFalse(CaptainDB(p).rows())
    def test_diagnostic(self):
        self.assertIn('88 percent',diagnostics('run system diagnostics',88)[1])
        self.assertEqual(diagnostics('purge corruption',88)[0],0)
    def test_reset(self):
        a=App.__new__(App);a.events=queue.Queue();a.volume_save_job=None;a.save_volume=Mock();a.cfg={};a.armed=True
        a.set_corruption(100)
        self.assertTrue(a.armed);self.assertEqual(a.cfg['sim_corruption'],0)
        self.assertGreater(a.reboot_until,time.monotonic())
    def test_windows_stop(self):
        e=Mock();stop=threading.Event();e.iterate.side_effect=stop.set
        windows_speech(e,'text',1,stop)
        e.stop.assert_called_once();e.endLoop.assert_called_once()
    def test_piper_stop(self):
        voice=NeuralVoice.__new__(NeuralVoice);voice.config={};voice.fx=VoiceFX();voice.synthesis_config=Mock()
        def synth(text,out,**kw):
            out.setparams((1,2,8000,0,'NONE',''));out.writeframes(bytes(16000))
        voice.voice=Mock();voice.voice.synthesize_wav.side_effect=synth
        stop=threading.Event();sd=MagicMock();stream=sd.RawOutputStream.return_value.__enter__.return_value
        stream.write.side_effect=lambda data:stop.set()
        with patch.dict('sys.modules',{'sounddevice':sd}):voice.speak('test',stop=stop)
        stream.abort.assert_called_once();stream.write.assert_called_once()
