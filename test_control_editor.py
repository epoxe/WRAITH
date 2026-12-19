import unittest,tempfile,json
from pathlib import Path
from controls import edit_command,delete_command,resolve_control,command_aliases
from core import load_config
from control_window import captured_key

class ControlEditorTests(unittest.TestCase):
    def setUp(self):
        self.binds={'request landing':'altleft+n','switch master mode':'b@0.65'}
        self.overrides={}
        self.mapping={'altleft':56,'n':49,'b':48,'f8':66,'f9':67,'ctrlleft':29}
    def test_add(self):
        b,a,name=edit_command(self.binds,self.overrides,None,'Raise Shields','shields up; power shields','f8',self.mapping)
        self.assertEqual(name,'raise shields')
        self.assertEqual(b[name],'f8')
        self.assertEqual(resolve_control('Shields up!',b,a),name)
        self.assertNotIn(name,self.binds)
    def test_edit_and_rename(self):
        b,a,name=edit_command(self.binds,self.overrides,'request landing','ATC please','call tower','ctrlleft+f9',self.mapping)
        self.assertNotIn('request landing',b)
        self.assertIsNone(resolve_control('contact atc',b,a))
        self.assertEqual(resolve_control('call tower',b,a),name)
        self.assertEqual(b[name],'ctrlleft+f9')
    def test_override_empty_alias(self):
        b,a,n=edit_command(self.binds,self.overrides,'request landing','request landing','','f9',self.mapping)
        self.assertEqual(command_aliases(n,a),())
        self.assertIsNone(resolve_control('contact atc',b,a))
    def test_conflicts_and_invalid(self):
        for name,alt,key in [('NAV mode','','f8'),('new command','contact atc','f8'),('status report','','f8'),('new command','','x'),('new command','','b@8'),('new command','','b+b')]:
            with self.assertRaises(ValueError):edit_command(self.binds,self.overrides,None,name,alt,key,self.mapping)
    def test_hold_and_capture(self):
        b,a,n=edit_command(self.binds,self.overrides,None,'boost test','','b@0.8',self.mapping)
        self.assertEqual(b[n],'b@0.8')
        self.assertEqual(captured_key('Control_L'),'ctrlleft')
        self.assertEqual(captured_key('F9'),'f9')
        self.assertEqual(captured_key('space'),'space')
    def test_delete_survives_reload(self):
        b,a=delete_command(self.binds,self.overrides,'switch master mode')
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'settings.json'
            path.write_text(json.dumps({'bindings':b,'control_aliases':a,'control_editor_version':1}))
            cfg=load_config(path)
            self.assertNotIn('switch master mode',cfg['bindings'])
            self.assertIsNone(resolve_control('nav mode',cfg['bindings'],cfg['control_aliases']))
    def test_saved_alias_survives_reload(self):
        b,a,n=edit_command(self.binds,self.overrides,None,'Shields up','raise shields','f8',self.mapping)
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'settings.json'
            path.write_text(json.dumps({'bindings':b,'control_aliases':a,'control_editor_version':1}))
            cfg=load_config(path)
            self.assertEqual(resolve_control('raise shields',cfg['bindings'],cfg['control_aliases']),n)
