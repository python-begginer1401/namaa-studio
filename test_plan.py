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

    def test_visual_topics(self):
        from plan import storyboard
        text='الصَّلَاةُ. الصيام. مساعدة الفقير. العدل. الوضوء. الصبر. ذكر الله. التواضع.'
        scenes=list(storyboard(text))
        self.assertEqual([s[1][1] for s in scenes],['mosque','moon','hands','scales','water','clock','beads','flower'])
        self.assertEqual(' '.join(s[0] for s in scenes),text)
        self.assertEqual(next(storyboard('في هذا الدرس','رمضان'))[1][1],'moon')
