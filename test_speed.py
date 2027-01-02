from unittest import TestCase,skipUnless
from unittest.mock import Mock
import io,os,wave,tempfile
from pathlib import Path
from engine import SpeechWindow,narrate,traces,paths,render

class SpeedTests(TestCase):
    def test_quota(self):
        clock=[0]
        def advance(seconds):clock[0]+=seconds
        window=SpeechWindow(lambda:clock[0],advance)
        times=[]
        for i in range(50):
            window.reserve()
            times.append(clock[0])
        self.assertEqual(times[:16],[0]*16)
        self.assertTrue(all(t-times[n]>=61 for n,t in enumerate(times[16:])))

    def test_order_and_cache(self):
        synth=Mock(side_effect=lambda line,voice:line)
        lines=['مرحبا','بالعالم','مرحبا','نماء']
        self.assertEqual(list(narrate([(x,None,0) for x in lines],'voice',synth)),lines)
        self.assertEqual(synth.call_count,3)

    def test_svg(self):
        for name in paths:
            self.assertTrue(all(len(stroke)==301 for stroke in traces(name)))

    @skipUnless(os.environ.get('VIDEO_TEST')=='1','Container integration only')
    def test_remote_encode(self):
        buffer=io.BytesIO()
        with wave.open(buffer,'wb') as sound:
            sound.setparams((1,2,24000,0,'NONE','NONE'))
            sound.writeframes(bytes(48000))
        with tempfile.TemporaryDirectory() as folder:
            render(folder,{},[(text,(text,kind,[]),.25) for text,kind in
                   [('السلام عليكم','mosque'),('القلب','heart')]],synth=lambda *_:buffer.getvalue())
            self.assertIn('00:00:01,250',Path(folder,'lesson.srt').read_text())
