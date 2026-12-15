import unittest
from pipeline import clean_email, clean_phone, clean_date, clean_amount, route

class CleaningTests(unittest.TestCase):
    def test_email(self):
        self.assertEqual(clean_email(' A@B.COM '), 'a@b.com')
        self.assertEqual(clean_email('bad-email'), '')
    def test_phone(self):
        self.assertEqual(clean_phone('+91 9876543210'), '919876543210')
        self.assertEqual(clean_phone('123'), '')
    def test_date(self):
        self.assertEqual(clean_date('16/11/2026'), '2026-11-16')
        self.assertEqual(clean_date('31/02/2026'), '')
    def test_amount(self):
        self.assertEqual(clean_amount('$12,000'), 12000)
        self.assertIsNone(clean_amount('-5'))

class RoutingTests(unittest.TestCase):
    def test_service_over_renewal(self):
        self.assertEqual(route(True,True,True,10,5,False,False,False,90,'New',300)[1], 'Service')
    def test_renewal(self):
        self.assertEqual(route(True,False,False,60,100,False,False,False,0,'New',0)[1], 'Renewals')
    def test_enterprise(self):
        self.assertEqual(route(False,False,False,9999,9999,False,False,False,60,'New',200)[1], 'Enterprise Sales')
    def test_dormant(self):
        self.assertEqual(route(False,False,False,9999,9999,False,False,True,0,'New',0)[1], 'Reactivation')
    def test_lapsed(self):
        self.assertEqual(route(True,False,False,-1,100,False,False,False,0,'New',0)[1], 'Win-back')
    def test_onboarding(self):
        self.assertEqual(route(True,False,False,365,30,False,False,False,0,'New',0)[1], 'Customer Success (Onboarding)')

if __name__ == '__main__':
    unittest.main()
