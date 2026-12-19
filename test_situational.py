import unittest
from situational import report, Advisory
from plan import collect
from types import SimpleNamespace as NS
class SituationalTests(unittest.TestCase):
    def test_missing(self): self.assertIn('No current',report({},'combat readiness'))
    def test_weapon(self): self.assertIn('not ready',report({'weapons':{'weapons':[{'name':'Laser'}]}},'combat readiness'))
    def test_zero(self): self.assertIn('decoy: 0',report({'weapons':{'countermeasures':[{'type':'COUNTERMEASURE_TYPE_DECOY'}]}},'combat readiness'))
    def test_zone(self):
        a=Advisory(); s={'actor':{'state':{'location':{'armistice_zone':False}}}}; self.assertIsNone(a.update(s,1,True,0)); s['actor']['state']['location']['armistice_zone']=True; self.assertIn('Entering',a.update(s,1,True,1)); self.assertIsNone(a.update(s,1,True,2))
    def test_model(self):
        m={}; self.assertEqual(collect([NS(type='response.output_text.delta',delta='hi'),NS(type='response.completed',response=NS(model='gpt-test'))],m),'hi'); self.assertEqual(m['model'],'gpt-test')
