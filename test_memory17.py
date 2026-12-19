import unittest,tempfile,queue
from pathlib import Path
from unittest.mock import Mock
from app import App
from captain_db import CaptainDB,handle_memory
class Memory17(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.path=Path(temp.name)/'db.sqlite3'
        self.app=App.__new__(App);self.app.db=CaptainDB(self.path);self.app.mode='Professional'
        self.app.events=queue.Queue();self.app.plan=None
    def test_screenshot(self):
        result=self.app.handle('how come when i told you to remember what time zone i mean you did not add it to the database')
        self.assertIn('Which time zone',result)
        self.assertEqual(self.app.db.rows(),[])
        self.assertIn('Saved Central Time',self.app.handle('Central Time'))
        self.app.db=CaptainDB(self.path)
        self.assertIn('Central Time',self.app.handle('What time zone am I in?'))
    def test_forms(self):
        for text in ['Please remember my timezone is central time','Can you remember that I am in Central Time?', "I'm in the Central time zone", 'Use central time from now on','Remember when I ask for the time I mean Central Time','set my time zone to central']:
            self.assertIn('Saved Central Time',self.app.handle(text),text)
        self.assertEqual(len(self.app.db.rows()),1)
    def test_update_and_context(self):
        for zone in ('Eastern','Central'):
            self.app.handle('remember my time zone is '+zone)
        for i in range(40):self.app.db.put('Notes',str(i),'test')
        self.assertEqual(self.app.db.context('when is the event')[0]['notes'],'Central Time')
        self.assertEqual(len(self.app.db.rows(category='Preferences')),1)
    def test_polite(self):
        self.app.handle('Could you please remember my ship is a MOLE?')
        self.assertEqual(CaptainDB(self.path).rows()[0]['notes'],'my ship is a MOLE')
    def test_failed_write(self):
        self.app.db.put=Mock(side_effect=OSError('disk full'))
        self.assertIn('could not',self.app.handle('remember my time zone is central'))
    def test_missing(self):
        self.app.db=None
        self.assertIn('unavailable',self.app.handle('Please remember my time zone is central'))
    def test_noncommand(self):
        self.assertIsNone(handle_memory(self.app.db,'What time is it in Central Time?'))
        self.assertEqual(self.app.db.rows(),[])
