"""Exercise the real worker with mocked audio and Windows input."""
import unittest
import queue
import threading
from unittest.mock import Mock, patch
from types import SimpleNamespace
from app import App

class FeedbackTests(unittest.TestCase):
    def run_command(self,armed=True,focused=True,reject=False,custom=False):
        a=App.__new__(App)
        a.cfg={'voice_index':0,'rate':175,'voice_engine':'windows','bindings':{'request landing':'altleft+n'}}
        if custom:a.control_profile=({'call the tower':'altleft+n'},{'call the tower':['request permission']})
        a.events=queue.Queue();a.jobs=Mock()
        a.stop=threading.Event();a.busy=threading.Event()
        a.ready_status=Mock(return_value='Ready');a.armed=armed
        a.volume=1.;a.command_chirps=True;a.chirp_failed=False;a.chirping=False
        a.handle=Mock(side_effect=AssertionError('Control routed to AI'))
        order=[]
        def get_job(timeout):
            return 'ask','request permission' if custom else 'contact atc'
        a.jobs.get.side_effect=get_job
        engine=Mock()
        engine.getProperty.return_value=[SimpleNamespace(id='voice')]
        engine.say.side_effect=lambda text:(order.append('speech'),a.stop.set())
        driver=Mock();driver.KEYBOARD_MAPPING={'altleft':56,'n':49}
        driver.keyDown.side_effect=lambda key:order.append('down')
        driver.press.side_effect=lambda key:False if reject else order.append('press')
        driver.keyUp.side_effect=lambda key:order.append('up')
        def send(name):
            order.append('rpc');return 'rejected' if reject else 'accepted'
        a.telemetry=SimpleNamespace(authenticated=True,actions=SimpleNamespace(names={'v_atc_request'},generation=1,send=send),snapshot=lambda:{'actor':{'state':{}}})
        with patch.dict('sys.modules',{'pyttsx3':SimpleNamespace(init=lambda:engine),'pydirectinput':driver}),patch('app.Plan'),patch('app.game_focused',return_value=focused),patch('app.play_chirp',side_effect=lambda *args,**kwargs:(order.append('chirp'),a.stop.set())) as sound:
            a.worker()
        if 'chirp' in order:self.assertEqual(sound.call_args.kwargs['kind'],'success')
        return order,engine
    def test_success_beep_after_release_no_speech(self):
        order,engine=self.run_command()
        self.assertEqual(order,['rpc','chirp'])
        engine.say.assert_not_called()
    def test_disarmed_or_unfocused_is_spoken(self):
        for kw in ({'armed':False},{'focused':False}):
            order,engine=self.run_command(**kw)
            self.assertEqual(order,['speech'])
            engine.say.assert_called_once()
    def test_rejected_is_spoken_not_beeped(self):
        order,engine=self.run_command(reject=True)
        self.assertEqual(order,['rpc','speech'])
        engine.say.assert_called_once()

    def test_custom_keyboard_only_rejected(self):
        order,engine=self.run_command(custom=True)
        self.assertEqual(order,['speech'])
        engine.say.assert_called_once()
