import unittest,threading,queue,time
from unittest.mock import Mock,patch
from types import SimpleNamespace
from ship_alerts import priority,enqueue,play_warning,speak_alerts
class AlertVoice(unittest.TestCase):
    def setUp(self):
        self.a=SimpleNamespace(cfg={'voice_depth':'Very deep','neural_length_scale':.90,'voice_glitches':True,'simulate_corruption':True},volume=.62,alert_audio=Mock(),alert_active=threading.Event(),alert_stop=threading.Event(),interrupt=threading.Event(),stop=threading.Event(),alarms=queue.PriorityQueue(),events=queue.Queue(),alert_rank=2,alert_fallback=False)
    def test_clean_voice(self):
        v=Mock();a=self.a
        play_warning(a,v,'Taking hull damage.',2)
        self.assertEqual(v.config['voice_depth'],'Very deep')
        self.assertFalse(v.config['voice_glitches'])
        self.assertFalse(v.config['simulate_corruption'])
        self.assertTrue(a.cfg['voice_glitches'])
        self.assertEqual(v.speak.call_args.args[1](),.62)
        self.assertIs(v.speak.call_args.kwargs['on_pcm'],a.alert_audio)
    def test_urgency(self):
        v=Mock();rates=[]
        for rank in (0,1,2):
            play_warning(self.a,v,'Warning',rank)
            rates.append(v.config['neural_length_scale'])
        self.assertTrue(rates[0]<rates[1]<rates[2])
    def test_preempt(self):
        a=self.a;a.alert_active.set()
        enqueue(a,'Taking hull damage.')
        self.assertFalse(a.alert_stop.is_set())
        enqueue(a,'Shields down.')
        self.assertTrue(a.alert_stop.is_set())
        enqueue(a,'Hull critical.')
        self.assertEqual(a.alarms.get()[2],'Hull critical.')
    def test_interrupt_and_cleanup(self):
        a=self.a;enqueue(a,'Shields down.')
        with patch('neural_voice.NeuralVoice') as model:
            def call(*args,**kwargs):
                self.assertTrue(a.interrupt.is_set())
                self.assertTrue(a.alert_active.is_set())
                a.stop.set()
            model.return_value.speak.side_effect=call
            speak_alerts(a,None)
            model.return_value.speak.assert_called_once()
            self.assertFalse(a.alert_active.is_set())
            self.assertTrue(a.events.empty())
