import unittest, struct
from cockpit import pcm_bars, animated_bars, personality_prompt
class CockpitTests(unittest.TestCase):
    def test_silence(self): self.assertEqual(pcm_bars(bytes(3200)),[0.0]*48)
    def test_signal(self): self.assertEqual(pcm_bars(struct.pack('<h', 17000)*1600),[1.0]*48)
    def test_animation(self): self.assertNotEqual(animated_bars(0),animated_bars(1))
    def test_personality(self): self.assertIn('Avoid jokes',personality_prompt('Professional'))

    def test_world_weary_personality(self):
        self.assertIn('world-weary',personality_prompt('Maximum sarcasm'))
        self.assertIn('actual useful answer first',personality_prompt('Maximum sarcasm'))
    def test_professional_greeting(self):
        from cockpit import startup_greeting,test_voice_line,situational_quip
        self.assertEqual(startup_greeting('Professional'),'Systems online. Ready for instructions.')
        self.assertEqual(test_voice_line('Professional'),'W.R.A.I.T.H. online, Captain. Voice systems operational.')
        self.assertEqual(situational_quip('Professional','timer'),'')
        self.assertTrue(situational_quip('Maximum sarcasm','timer'))
