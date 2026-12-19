import unittest, queue, threading
from unittest.mock import Mock, MagicMock, patch
from types import SimpleNamespace
from app import App

class PttTests(unittest.TestCase):
    def exercise(self,mode,states,speaking=False):
        app=App.__new__(App)
        app.cfg={'ptt_vk':164,'ptt_cancel_chords':True}
        app.events=queue.Queue();app.jobs=queue.Queue()
        app.ready_status=lambda:'Ready'
        app.voice_mode=mode
        app.stop=threading.Event();app.busy=threading.Event();app.muted=threading.Event()
        app.mic_error=None;app.speaking=speaking
        if speaking:app.busy.set()
        sd=MagicMock()
        sd.query_devices.return_value={'name':'Mock input'}
        rec=Mock()
        rec.FinalResult.return_value='{"text":"gear down"}'
        vosk=Mock();vosk.KaldiRecognizer.return_value=rec
        index=[-1]
        def key_state(key):
            if key==164:
                index[0]+=1
                if index[0]>=len(states)-1:app.stop.set()
            return 0x8000 if key in states[index[0]] else 0
        win=SimpleNamespace(user32=SimpleNamespace(GetAsyncKeyState=key_state))
        with patch.dict('sys.modules',{'vosk':vosk,'sounddevice':sd}),patch('app.MODEL') as model,patch('app.sys.platform','win32'),patch('app.ctypes.windll',win,create=True):
            model.exists.return_value=True
            app.listen()
        self.assertIsNone(app.mic_error)
        if speaking:self.assertTrue(app.interrupt.is_set())
        self.assertEqual(app.jobs.get_nowait(),('ask_logged','gear down'))
        self.assertTrue(app.jobs.empty())
        rec.FinalResult.assert_called_once()
    def test_movement_before_alt(self):
        self.exercise('Both',[{87},{87,164},{87,164,160},{87}])
    def test_extra_key_during_alt(self):
        self.exercise('Push-to-talk',[set(),{164},{164,78},{164},set()])

    def test_interrupt_during_speech(self):
        self.exercise('Both',[set(),{164,87},{164},set()],True)
