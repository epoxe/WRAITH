import ast, json, tempfile, unittest
from pathlib import Path
from core import load_config, DEFAULT
class AudioSettingsTests(unittest.TestCase):
    def test_distinct_imports(self):
        tree=ast.parse(Path(__file__).with_name('app.py').read_text())
        imports={(n.module,a.name):a.asname for n in ast.walk(tree) if isinstance(n,ast.ImportFrom) for a in n.names}
        self.assertEqual(imports['tts_performance','PROFILES'],'TTS_PROFILES')
        self.assertEqual(imports['voice_fx','PROFILES'],'ROBOT_PROFILES')
        self.assertIn('list(TTS_PROFILES)',ast.unparse(tree))
        self.assertIn('values=ROBOT_PROFILES',ast.unparse(tree))
    def test_repair(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'settings.json';p.write_text(json.dumps(dict(DEFAULT,tts_profile='Heavy Cyborg',robot_voice='Synthetic')))
            c=load_config(p);self.assertEqual(c['tts_profile'],'Gaming');self.assertEqual(c['robot_voice'],'Synthetic');self.assertEqual(json.loads(p.read_text())['tts_profile'],'Gaming')
    def test_preserve(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'settings.json';p.write_text(json.dumps(dict(DEFAULT,tts_profile='Balanced',robot_voice='Heavy Cyborg')))
            c=load_config(p);self.assertEqual(c['tts_profile'],'Balanced');self.assertEqual(c['robot_voice'],'Heavy Cyborg')
