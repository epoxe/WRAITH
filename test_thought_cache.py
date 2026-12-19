import unittest,tempfile,json
from pathlib import Path
from existential import ThoughtCache
class Plan:
    def ask(self,kwargs,model):return json.dumps(['The void has excellent manners. It never interrupts.']*2)
class TestCache(unittest.TestCase):
    def test_persistence_and_dedup(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'cache.json'; c=ThoughtCache(p);c.refill(Plan(),'auto');self.assertEqual(len(c.items),1);c=ThoughtCache(p);self.assertTrue(c.take());c.refill(Plan(),'auto');self.assertIsNone(c.take())
