import unittest
from ship_alerts import Watch,display
def frame(h=1,s=1,p=100,name='A',mode='SCM'):
    return {'vehicle':{'state':{'name':name,'health':h,'shields':{'level':s},'master_mode':{'mode':mode}}},'actor':{'vitals':{'health':{'current':p,'max':100}}}}
class Alerts(unittest.TestCase):
    def test_damage(self):
        w=Watch();self.assertFalse(w.update(frame(),0))
        self.assertEqual([k for k,l in w.update(frame(.9,.8,90),1)],['Hull','Shields','Pilot'])
        self.assertFalse(w.update(frame(.8,.7,80),2))
        self.assertEqual(len(w.update(frame(.2,.2,25),3)),3)
        self.assertIn('Shields down',str(w.update(frame(.2,0,25),4)))
    def test_nav(self):
        w=Watch();w.update(frame(),0)
        self.assertFalse(w.update(frame(s=0,mode='NAV'),1))
    def test_switch(self):
        w=Watch();w.update(frame(),0)
        self.assertFalse(w.update(frame(.1,0,name='B'),1))
    def test_stale(self):
        w=Watch();w.update(frame(),0)
        self.assertFalse(w.update(frame(.1,.1,1),4))
    def test_missing(self):
        w=Watch();w.update(frame(),0)
        self.assertFalse(w.update({},1))
        self.assertFalse(w.update(frame(.3,0),2))
    def test_display(self):
        self.assertEqual(display(frame(.55,.2,99)),'Hull 55% | Shields 20% | Pilot 99%')
    def test_repair(self):
        w=Watch();w.update(frame(.2,.2,20),0)
        self.assertFalse(w.update(frame(),1))

class DashboardTests(unittest.TestCase):
    def test_live(self):
        from ship_alerts import dashboard
        data=frame(.63,.25,98)
        data['actor']['state']={'uec_balance':'1234567890'}
        self.assertEqual(dashboard(data),('25%','63%','98%','1,234,567,890'))
    def test_zero(self):
        from ship_alerts import dashboard
        data=frame(0,0,0)
        data['actor']['state']={'uec_balance':0}
        self.assertEqual(dashboard(data),('0%','0%','0%','0'))
    def test_partial(self):
        from ship_alerts import dashboard
        self.assertEqual(dashboard({}),('—',)*4)
        self.assertEqual(dashboard({'actor':{'state':{'uec_balance':'9007199254740993'}}}),('—','—','—','9,007,199,254,740,993'))
