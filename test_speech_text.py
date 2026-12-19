import unittest
from speech_text import speech_text
class SpeechTests(unittest.TestCase):
    def test_markdown(self):
        self.assertEqual(speech_text('**Hello**, Captain.\n- Landing gear is deployed.'),'Hello, Captain. Landing gear is deployed.')
    def test_table_and_url(self):
        s='Captain, four planets:\n\n| Planet | Major City | Environment |\n|---|---|---|\n| **Hurston** | Lorville | Wasteland |\n| **Crusader** | Orison | Gas giant |\n\n([robertsspaceindustries.com](https://robertsspaceindustries.com/a?utm_source=openai))'
        result=speech_text(s)
        self.assertEqual(result,'Captain, four planets: Hurston, Lorville, Wasteland. Crusader, Orison, Gas giant.')
    def test_named_link(self):
        self.assertEqual(speech_text('According to [the RSI website](https://example.com/a(b)), that works.'),'According to the RSI website, that works.')
    def test_citations(self):
        self.assertEqual(speech_text('It works [1] 【source】 \ue200cite\ue202turn0search1\ue201.'),'It works.')
    def test_url_and_address(self):
        self.assertNotIn('example.com',speech_text('See https://example.com/pages.'))
        self.assertNotIn('127.0.0.1',speech_text('Connect to 127.0.0.1:2942.'))
    def test_code(self):
        self.assertEqual(speech_text('Here is the command:\n```cmd\nfoo --bar\n```\nDone.'),'Here is the command: Done.')
    def test_numbers(self):
        self.assertEqual(speech_text('The game is on 4.10.3. You have 3.5 SCU.'),'The game is on 4.10.3. You have 3.5 SCU.')
    def test_bounds(self):
        s=speech_text('This is a sentence. '*100,max_chars=100)
        self.assertTrue(s.endswith('The rest is in the terminal.'))
        self.assertLess(len(s),130)
    def test_plain(self):
        self.assertEqual(speech_text('WRAITH online, Captain.'),'WRAITH online, Captain.')

    def test_telemetry(self):
        result=speech_text('Fresh telemetry: {"name":"MOLE","flight":{"landed":true}}')
        self.assertEqual(result,'Fresh ship telemetry is available. name: MOLE. flight landed: yes.')
    def test_email(self):
        self.assertEqual(speech_text('Contact support@example.com for help.'),'Contact for help.')
