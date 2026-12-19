import unittest,threading,tempfile
from pathlib import Path
from unittest.mock import Mock,patch
from types import SimpleNamespace
from voice_engines import VoiceRouter,KokoroVoice,QwenVoice,float_pcm
from core import load_config

class EngineTests(unittest.TestCase):
    def test_kokoro_speaker_and_speed(self):
        v=KokoroVoice.__new__(KokoroVoice)
        v.config={'kokoro_voice':'bm_george'}
        v.model=Mock();v.model.create.return_value=([-.5,0,.5],24000)
        data,rate=v.synthesize('Test',.8)
        self.assertEqual((len(data),rate),(6,24000))
        v.model.create.assert_called_once_with('Test',voice='bm_george',speed=1.25,lang='en-gb')
    def test_qwen_emotion(self):
        v=QwenVoice.__new__(QwenVoice);v.model=Mock()
        v.model.generate_custom_voice.return_value=([[0.,.1]],24000)
        v.synthesize('Shield warning',.8,critical=True)
        self.assertIn('urgent',v.model.generate_custom_voice.call_args.kwargs['instruct'])
    def test_fallback_and_selection_change(self):
        cfg={'voice_engine':'kokoro'}
        with patch('voice_engines.KokoroVoice',side_effect=RuntimeError('missing')) as k, patch('neural_voice.NeuralVoice') as p, patch('voice_engines.QwenVoice') as q:
            r=VoiceRouter(None,cfg)
            r.speak('one');r.speak('two')
            self.assertEqual(k.call_count,1)
            self.assertEqual(p.return_value.speak.call_count,2)
            cfg['voice_engine']='qwen';r.speak('three')
            q.return_value.speak.assert_called_once()
    def test_partial_playback_never_replayed(self):
        with patch('voice_engines.KokoroVoice') as k,patch('neural_voice.NeuralVoice') as p:
            def broken(*args,**kwargs):
                kwargs['on_pcm'](b'xx')
                raise RuntimeError('device')
            k.return_value.speak.side_effect=broken
            with self.assertRaisesRegex(RuntimeError,'after playback began'):
                VoiceRouter(None,{'voice_engine':'kokoro'}).speak('test')
            p.assert_not_called()
    def test_cancelled_does_not_load(self):
        stop=threading.Event();stop.set()
        with patch('voice_engines.KokoroVoice') as k:
            VoiceRouter(None,{'voice_engine':'kokoro'}).speak('test',stop=stop)
            k.assert_not_called()
    def test_config_migration(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'settings.json';p.write_text('{"voice_engine":"neural","voice_volume":0.42}')
            c=load_config(p);self.assertEqual(c['voice_engine'],'kokoro');self.assertEqual(c['voice_volume'],.42)
            p.write_text('{"voice_engine":"neural","voice_engine_migrated":true}')
            self.assertEqual(load_config(p)['voice_engine'],'neural')
    def test_pcm_reject_nonfinite(self):
        with self.assertRaises(ValueError):float_pcm([float('nan'),0],24000)
