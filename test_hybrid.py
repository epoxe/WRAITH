import unittest
from unittest.mock import Mock
from types import SimpleNamespace
from hybrid import route, action_for, EXPECTED

class HybridTests(unittest.TestCase):
    def setup_link(self,names,result='accepted',snapshot=None):
        link=SimpleNamespace(names=set(names),generation=1,send=Mock(return_value=result))
        telemetry=SimpleNamespace(actions=link,snapshot=snapshot or (lambda:{}))
        return link,telemetry
    def run_route(self,telemetry,phrase='toggle lights',binding='toggle lights',armed=True,focused=True):
        driver=Mock();driver.KEYBOARD_MAPPING={'l':38,'n':49}
        out=route(binding,phrase,{'toggle lights':'l','toggle landing gear':'n'},armed,lambda:focused,lambda:driver,telemetry)
        return out,driver
    def test_direct(self):
        link,t=self.setup_link(['v_lights']);out,d=self.run_route(t)
        self.assertTrue(out[0]);link.send.assert_called_once_with('v_lights');d.press.assert_not_called()
    def test_fallback(self):
        link,t=self.setup_link([]);out,d=self.run_route(t)
        self.assertFalse(out[0]);d.press.assert_not_called();link.send.assert_not_called()
    def test_no_retry(self):
        for status in ('uncertain: timeout','rejected: inactive'):
            link,t=self.setup_link(['v_lights'],status);out,d=self.run_route(t)
            self.assertFalse(out[0]);d.press.assert_not_called()
    def test_unknown_action_fallback(self):
        link,t=self.setup_link(['v_lights'],'unavailable');out,d=self.run_route(t)
        self.assertFalse(out[0]);d.press.assert_not_called()
    def test_guard(self):
        for armed,focused in ((False,True),(True,False)):
            link,t=self.setup_link(['v_lights']);out,d=self.run_route(t,armed=armed,focused=focused)
            self.assertFalse(out[0]);link.send.assert_not_called();d.press.assert_not_called()
    def test_directional_alias(self):
        self.assertEqual(action_for('toggle landing gear','please lower the landing gear'),'v_deploy_landing_system')
        self.assertEqual(action_for('toggle landing gear','put the gear up'),'v_retract_landing_system')
        self.assertEqual(action_for('switch master mode','switch over to nav mode'),'v_master_mode_set_nav')
    def test_already_gear_down(self):
        snap=lambda:{'vehicle':{'state':{'flight':{'state':{'gear':EXPECTED['v_deploy_landing_system'][1]}}}}}
        link,t=self.setup_link(['v_deploy_landing_system'],snapshot=snap);out,d=self.run_route(t,'gear down','toggle landing gear')
        self.assertTrue(out[0]);link.send.assert_not_called();d.press.assert_not_called()
    def test_missing_directional_state(self):
        link,t=self.setup_link([]);out,d=self.run_route(t,'gear down','toggle landing gear')
        self.assertFalse(out[0]);d.press.assert_not_called()
    def test_sequence_preflight(self):
        link,t=self.setup_link(['v_master_mode_set_scm']);out,d=self.run_route(t,'prepare for combat',None)
        self.assertFalse(out[0]);link.send.assert_not_called()
    def test_sequence_verified(self):
        state={'name':'Arrow','master_mode':{'mode':'VEHICLE_MASTER_MODE_NAV'},'power':{}}
        link,t=self.setup_link(['v_master_mode_set_scm','v_power_set_shields_on','v_power_set_weapons_on'],snapshot=lambda:{'vehicle':{'state':state}})
        def send(name):
            path,value=EXPECTED[name];state[path[0]][path[1]]=value;return 'accepted'
        link.send.side_effect=send
        out,d=self.run_route(t,'prepare for combat',None)
        self.assertFalse(out[0]);link.send.assert_not_called()
