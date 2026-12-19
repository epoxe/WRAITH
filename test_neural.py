import unittest
from neural_voice import speed_scale, volume_scale, apply_volume
import struct
class NeuralTests(unittest.TestCase):
    def test_default(self): self.assertEqual(speed_scale(1.12),1.12)
    def test_bounds(self): self.assertEqual((speed_scale(0),speed_scale(3)),(.7,1.5))

class VolumeTests(unittest.TestCase):
    def test_bounds(self):
        self.assertEqual((volume_scale(-2),volume_scale(3),volume_scale(None),volume_scale(float('nan'))),(0,1,1,1))
    def test_unity(self):
        pcm=struct.pack('<3h',-32768,5000,32767)
        self.assertEqual(apply_volume(pcm,1),pcm)
    def test_zero(self):
        self.assertEqual(apply_volume(struct.pack('<2h',-30000,30000),0),bytes(4))
    def test_half(self):
        pcm=struct.pack('<3h',-32768,8000,32766)
        self.assertEqual(struct.unpack('<3h',apply_volume(pcm,.5)),(-16384,4000,16383))
    def test_malformed(self):
        with self.assertRaises(ValueError): apply_volume(b'x',.5)

class PaceMigrationTests(unittest.TestCase):
    def test_pace_upgrade(self):
        import tempfile, json
        from pathlib import Path
        from core import load_config
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'settings.json'
            p.write_text(json.dumps({'neural_length_scale':1.12,'voice_depth':'Very deep'}))
            cfg=load_config(p)
            self.assertEqual(cfg['neural_length_scale'],0.90)
            self.assertEqual(cfg['voice_depth'],'Very deep')
            saved=json.loads(p.read_text()); saved['neural_length_scale']=1.12
            p.write_text(json.dumps(saved))
            self.assertEqual(load_config(p)['neural_length_scale'],1.12)
