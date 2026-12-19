import unittest,tempfile
from pathlib import Path
from core import *
class Tests(unittest.TestCase):
 def test_wake(self):
  self.assertEqual(wake_split('Computer, toggle lights',['computer']),'toggle lights')
  self.assertEqual(wake_split('Computer',['computer']),'')
  self.assertIsNone(wake_split('my computer is broken',['computer']))
 def test_memory(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'memory.json';self.assertEqual(read_memory(p),[]);save_memory(p,['test']);self.assertEqual(read_memory(p),['test'])
 def test_config(self):
  with tempfile.TemporaryDirectory() as d:
   self.assertTrue(load_config(Path(d)/'settings.json')['controls_enabled'])
 def test_controls_default_migration(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'settings.json'
   p.write_text(json.dumps({'controls_enabled':False,'voice_volume':.42,'bindings':{'request landing':'f8'}}))
   c=load_config(p)
   self.assertTrue(c['controls_enabled'])
   self.assertEqual(c['voice_volume'],.42)
   self.assertEqual(c['bindings']['request landing'],'f8')
   saved=json.loads(p.read_text())
   self.assertTrue(saved['controls_default_on_migrated'])
   saved['controls_enabled']=False
   p.write_text(json.dumps(saved))
   self.assertFalse(load_config(p)['controls_enabled'])
 def test_upgrade_binding(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'settings.json'; p.write_text(json.dumps({'bindings':{'request landing':'f9'}}))
   self.assertEqual(load_config(p)['bindings'],{'request landing':'f9','switch master mode':'b@0.65'})
   p.write_text(json.dumps({'bindings':{'switch master mode':'f10'}}))
   self.assertEqual(load_config(p)['bindings']['switch master mode'],'f10')
 def test_stale(self):
  t=Telemetry(Path('unused'));t.sections={'old':(time.monotonic()-5,{}),'new':(time.monotonic(),{'a':1})};self.assertEqual(t.snapshot(),{'new':{'a':1}})
if __name__=='__main__':unittest.main()
