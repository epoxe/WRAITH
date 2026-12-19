import unittest
from spending import Spending
class SpendingTests(unittest.TestCase):
    def test_aggregation(self):
        s=Spending(); f=lambda n:{'actor':{'state':{'uec_balance':str(n)}}}
        self.assertIsNone(s.update(f(100000),now=0));self.assertIsNone(s.update(f(90000),now=1));self.assertIsNone(s.update(f(80000),now=2));self.assertIn('20,000',s.update(f(80000),now=4)[1]);self.assertIsNone(s.update(f(70000),now=5));self.assertIsNone(s.update(f(70000),now=8));self.assertIn('10,000',s.update(f(70000),now=19)[1])
    def test_reconnect(self):
        s=Spending();f=lambda n:{'actor':{'state':{'uec_balance':n}}}
        s.update(f(100),now=0,connection=1);s.update(f(0),now=1,connection=2);self.assertIsNone(s.update(f(0),now=4,connection=2));s.update({},now=5);self.assertIsNone(s.update(f(10),now=6))
    def test_large_and_professional(self):
        s=Spending();f=lambda n:{'actor':{'state':{'uec_balance':n}}}
        s.update(f(500000),now=0);s.update(f(0),now=1);self.assertEqual(s.update(f(0),professional=True,now=3),('spend_big','500,000 credits spent.'))
