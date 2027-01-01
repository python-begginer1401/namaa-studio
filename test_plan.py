import unittest
from plan import phrases,stamp,subtitles,kind

class TestPlan(unittest.TestCase):
    def test_text(self):
        s='عليه السلام، '+('الصلاة والسلام على محمد وآل محمد. '*200)
        self.assertEqual(' '.join(phrases(s)),s.strip())
    def test_time(self):
        self.assertEqual(stamp(3599.9998),'01:00:00.000')
        self.assertIn('00:00:02,500',subtitles([(0,2.5,'مرحبا')]))
    def test_map(self):
        self.assertEqual(kind('آثار'),'map')
