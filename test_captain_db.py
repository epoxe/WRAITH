from captain_db import *
import unittest,tempfile
class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.path=Path(self.temp.name)/'db.sqlite3';self.db=CaptainDB(self.path)
    def tearDown(self):self.temp.cleanup()
    def test_persistence(self):
        self.db.put('Hostiles','BlackViper','Attacked my MOLE.')
        self.assertEqual(CaptainDB(self.path).lookup('blackviper')[0]['notes'],'Attacked my MOLE.')
    def test_contact_reclassify(self):
        handle_memory(self.db,'Add BlackViper to my kill-on-sight list. He attacked my MOLE outside Levski.')
        result=handle_memory(self.db,'Mark BlackViper as friendly')
        self.assertIn('friendly',result)
        rows=self.db.lookup('blackviper');self.assertEqual(len(rows),1);self.assertEqual(rows[0]['category'],'Friendlies');self.assertIn('Levski',rows[0]['notes'])
    def test_voice_site(self):
        self.assertIn('hostile',handle_memory(self.db,'i want to kill player black viper on site'))
        self.assertIn('black viper',handle_memory(self.db,'show my kill on sight list'))
    def test_note_and_lookup(self):
        handle_memory(self.db,'Add BlackViper to my kill on sight list because attacked my Mole')
        self.assertIn('attacked my Mole',handle_memory(self.db,'Do we know anything about BlackViper?'))
    def test_remove_preserve(self):
        self.db.put('Hostiles','X','note')
        handle_memory(self.db,'Remove X from my KOS list')
        self.assertEqual(self.db.lookup('x')[0]['category'],'Contacts')
        self.assertEqual(self.db.lookup('x')[0]['notes'],'note')
    def test_categories(self):
        handle_memory(self.db,'Save ship MOLE: Helix head')
        self.assertIn('MOLE',handle_memory(self.db,'show my fleet'))
        handle_memory(self.db,'Remember that my home station is Levski')
        self.assertEqual(self.db.lookup('home station')[0]['notes'],'Levski')
    def test_legacy_once(self):
        legacy=Path(self.temp.name)/'memory.json';legacy.write_text('["My home is Levski"]')
        db=CaptainDB(self.path,legacy);self.assertEqual(len(db.rows()),1);db.clear()
        self.assertEqual(CaptainDB(self.path,legacy).rows(),[])
        self.assertTrue(legacy.exists())
    def test_import_no_overwrite(self):
        self.db.put('Hostiles','BlackViper','old')
        file=Path(self.temp.name)/'export.json';self.db.export_file(file)
        self.db.put('Friendlies','BlackViper','new')
        self.assertEqual(self.db.import_file(file),0)
        self.assertEqual(self.db.lookup('BlackViper')[0]['category'],'Friendlies')
    def test_import_rollback(self):
        f=Path(self.temp.name)/'bad.json';f.write_text(json.dumps({'version':1,'records':[{'category':'Hostiles','name':'x','notes':''},{'category':'bad','name':'y','notes':''}]}))
        with self.assertRaises(ValueError):self.db.import_file(f)
        self.assertEqual(self.db.rows(),[])
    def test_relevant_context(self):
        self.db.put('Hostiles','Xander','note')
        self.db.put('Fleet','MOLE','other')
        self.assertEqual(self.db.context('Who is Xander?',1)[0]['name'],'Xander')
    def test_not_command(self):
        self.assertIsNone(handle_memory(self.db,'How do I add a contact?'))
        self.assertEqual(self.db.rows(),[])
    def test_edit_delete(self):
        ident=self.db.put('Notes','Old','one')
        self.db.edit(ident,'Notes','New','two')
        self.assertEqual(self.db.lookup('new')[0]['notes'],'two')
        self.db.remove(ident);self.assertEqual(self.db.rows(),[])
