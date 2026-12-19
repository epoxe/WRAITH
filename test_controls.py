import unittest
from unittest.mock import Mock
from controls import *
class ControlsTests(unittest.TestCase):
    def test_aliases(self):
        binding={'request landing':'leftalt+n'}
        for phrase in ['requests take off','request takeoff','request landing clearance','contact ATC']:
            self.assertEqual(resolve_control(phrase,binding),'request landing')
        self.assertIsNone(resolve_control('what is the request takeoff key?',binding))
        self.assertIsNone(resolve_control('request takeoff',{}))
    def test_modifier_conversion(self):self.assertEqual(binding_keys('leftalt+n'),['altleft','n'])
    def test_single_chord(self):
        driver=Mock();driver.KEYBOARD_MAPPING={'altleft':56,'n':49}
        self.assertTrue(send_binding(driver,'leftalt+n',lambda:True)[0])
        driver.keyDown.assert_called_once_with('altleft');driver.press.assert_called_once_with('n');driver.keyUp.assert_called_once_with('altleft')
    def test_unmapped_and_focus(self):
        driver=Mock();driver.KEYBOARD_MAPPING={'n':49}
        self.assertFalse(send_binding(driver,'leftalt+n',lambda:True)[0])
        self.assertFalse(send_binding(driver,'n',lambda:False)[0])
        driver.press.assert_not_called()
    def test_focus_change(self):
        driver=Mock();driver.KEYBOARD_MAPPING={'altleft':56,'n':49}
        self.assertFalse(send_binding(driver,'leftalt+n',Mock(side_effect=[True,True,False]))[0])
        driver.keyUp.assert_called_once_with('altleft');driver.press.assert_not_called()

    def test_master_mode_and_gear_aliases(self):
        bindings={'switch master mode':'b@0.65','toggle landing gear':'n'}
        for phrase in ('NAV mode','SCM mode','switch to NAV mode','engage SCM mode'):
            self.assertEqual(resolve_control(phrase,bindings),'switch master mode')
        for phrase in ('extend landing gear','retract landing gear','gear up','gear down'):
            self.assertEqual(resolve_control(phrase,bindings),'toggle landing gear')
        self.assertIsNone(resolve_control('what is NAV mode',bindings))
    def test_hold_and_release(self):
        driver=Mock();driver.KEYBOARD_MAPPING={'b':48}
        now=[0.]
        def sleep(seconds):now[0]+=seconds
        self.assertTrue(send_binding(driver,'b@0.65',lambda:True,sleep,lambda:now[0])[0])
        self.assertAlmostEqual(now[0],.65)
        driver.keyDown.assert_called_once_with('b')
        driver.keyUp.assert_called_once_with('b')
        driver.press.assert_not_called()
    def test_hold_focus_loss_releases(self):
        driver=Mock();driver.KEYBOARD_MAPPING={'b':48}
        now=[0.]
        def sleep(seconds):now[0]+=seconds
        self.assertFalse(send_binding(driver,'b@0.65',lambda:now[0]<.15,sleep,lambda:now[0])[0])
        driver.keyUp.assert_called_once_with('b')
    def test_hold_invalid(self):
        for binding in ('b@5','b@nan','b@0','b@-1'):
            with self.assertRaises(ValueError):parse_binding(binding)
    def test_execute_errors(self):
        driver=Mock();driver.KEYBOARD_MAPPING={'b':48}
        factory=Mock(return_value=driver)
        self.assertFalse(execute_control('switch master mode',{'switch master mode':'b@0.65'},False,lambda:True,factory)[0])
        factory.assert_not_called()
        self.assertFalse(execute_control('switch master mode',{'switch master mode':'b@0.65'},True,lambda:False,factory)[0])
        factory.assert_not_called()
        driver.press.side_effect=RuntimeError('driver failed')
        self.assertFalse(execute_control('switch master mode',{'switch master mode':'b'},True,lambda:True,factory)[0])
    def test_release_error(self):
        driver=Mock();driver.KEYBOARD_MAPPING={'altleft':56,'n':49}
        driver.keyUp.return_value=False
        self.assertFalse(execute_control('request landing',{'request landing':'altleft+n'},True,lambda:True,lambda:driver)[0])
