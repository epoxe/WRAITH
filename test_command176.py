import unittest
from types import SimpleNamespace
from unittest.mock import Mock
from core import DEFAULT
from upgrades import match_intent
from hybrid import route, action_for, ActionVerifier, EXPECTED

DOWN=EXPECTED['v_deploy_landing_system'][1]
UP=EXPECTED['v_retract_landing_system'][1]
def frame(seq=1,gear=UP,name='Arrow',**kw):
    return {'header':{'sequence':seq},'vehicle':{'state':{'name':name,'flight':{'state':{'gear':gear}},**kw}}}

class Recognition(unittest.TestCase):
    def test_variants(self):
        cases={'deploying landing gear':'v_deploy_landing_system','retracting landing gear':'v_retract_landing_system','deply landing gear':'v_deploy_landing_system','please extend the gear right now':'v_deploy_landing_system','putting the gear up':'v_retract_landing_system','requesting takeoff':'v_atc_request','switching to nav mode':'v_master_mode_set_nav','could you call the tower':'v_atc_request','toggl landing gear':'v_toggle_landing_system'}
        for phrase,expected in cases.items():
            with self.subTest(phrase=phrase):
                binding,intent,clarify=match_intent(phrase,DEFAULT['bindings'],{})
                self.assertIsNone(clarify)
                self.assertEqual(action_for(binding,intent),expected)
    def test_no_guess_on_questions_or_compound_phrases(self):
        for phrase in ["don't deploy landing gear",'why deploying landing gear','gear down or gear up','deploy landing gear and contact atc','i deployed landing gear','if needed deploy landing gear']:
            b,p,c=match_intent(phrase,DEFAULT['bindings'],{})
            self.assertIsNone(b)
    def test_multiple_actions_ambiguous(self):
        b,i,c=match_intent('switc master mode',DEFAULT['bindings'],{})
        self.assertEqual(action_for(b,i),'v_master_mode_cycle')

class Verification(unittest.TestCase):
    def setUp(self):
        self.snapshot=frame()
        self.link=SimpleNamespace(names={'v_deploy_landing_system','v_retract_landing_system','v_atc_request','v_master_mode_set_nav'},generation=1,send=Mock(return_value='accepted'))
        self.t=SimpleNamespace(actions=self.link,snapshot=lambda:self.snapshot,authenticated=True)
        self.verifier=ActionVerifier()
    def send(self,phrase='deploy landing gear',binding='toggle landing gear'):
        return route(binding,phrase,DEFAULT['bindings'],True,lambda:True,Mock(),self.t,verifier=self.verifier)
    def test_immediate_accept_then_delayed_confirmation(self):
        self.assertEqual(self.send(),(True,'Command accepted.'))
        self.link.send.assert_called_once_with('v_deploy_landing_system')
        self.assertFalse(self.verifier.poll(frame(2,UP),1))
        self.assertEqual(self.verifier.poll(frame(3,DOWN),1),['Landing gear deployed'])
        self.assertFalse(self.verifier.poll(frame(4,DOWN),1))
        self.link.send.assert_called_once()
    def test_timeout_silent(self):
        self.verifier.register('v_deploy_landing_system',EXPECTED['v_deploy_landing_system'],self.snapshot,1,now=0)
        self.assertFalse(self.verifier.poll(frame(2,DOWN),1,now=13))
        self.assertFalse(self.verifier.pending)
    def test_no_observable_atc_state_is_success(self):
        self.assertEqual(self.send('contact atc','request landing'),(True,'Command accepted.'))
        self.assertFalse(self.verifier.pending)
    def test_old_frame_and_changed_ship_do_not_confirm(self):
        self.send()
        self.assertFalse(self.verifier.poll(frame(1,DOWN),1))
        self.assertFalse(self.verifier.poll(frame(2,DOWN,name='Gladius'),1))
        self.assertFalse(self.verifier.pending)
    def test_disconnect_discards_confirmation(self):
        self.send()
        self.assertFalse(self.verifier.poll(frame(2,DOWN),2))
        self.assertFalse(self.verifier.pending)
    def test_rejected_is_failure(self):
        self.link.send.return_value='rejected: inactive'
        self.assertFalse(self.send()[0])
        self.assertFalse(self.verifier.pending)
    def test_nav_enum(self):
        self.snapshot=frame(master_mode={'mode':'VEHICLE_MASTER_MODE_SCM'})
        self.assertTrue(self.send('nav mode','switch master mode')[0])
        self.assertEqual(self.verifier.poll(frame(2,master_mode={'mode':'VEHICLE_MASTER_MODE_NAVIGATION'}),1),['NAV mode active'])
    def test_reversing_pending_command(self):
        self.send()
        self.assertEqual(self.send('retract landing gear'),(True,'Command accepted.'))
        self.link.send.assert_called_with('v_retract_landing_system')
        self.assertFalse(self.verifier.poll(frame(2,DOWN),1))
        self.assertEqual(self.verifier.poll(frame(3,UP),1),['Landing gear retracted'])
