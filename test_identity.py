import unittest
from app import App
from speech_text import speech_text
class IdentityTests(unittest.TestCase):
    def test_identity(self):
        response=App.__new__(App).handle('What does Wraith stand for?')
        self.assertEqual(response,'W.R.A.I.T.H. stands for Warfare & Reconnaissance Autonomous Intelligence for Tactical Hunting.')
        self.assertEqual(speech_text(response),'Wraith stands for Warfare and Reconnaissance Autonomous Intelligence for Tactical Hunting.')
