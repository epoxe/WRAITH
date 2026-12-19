import unittest
from welcome import Welcome
class TestWelcome(unittest.TestCase):
    def test_session(self):
        w=Welcome(); f={'game':{'state':'GAME_STATE_IN_GAME'},'actor':{'state':{'location':{'hierarchy':[{'display_name':'Levski'}]}}}}
        self.assertIsNone(w.update(f,0));self.assertIsNone(w.update(f,4,False));self.assertIn('Levski',w.update(f,5));self.assertIsNone(w.update({},6));self.assertIsNone(w.update(f,20));w.update({'game':{'state':'GAME_STATE_FRONT_END'}},21);w.update(f,22);self.assertIn('Levski',w.update(f,26))
    def test_unknown(self):
        w=Welcome();f={'game':{'state':'GAME_STATE_IN_GAME'}};w.update(f,0);self.assertIsNone(w.update(f,4));line=w.update(f,12,professional=True);self.assertIn('not yet available',line);self.assertIn('Awaiting system',line);self.assertNotIn('nominal',line)
