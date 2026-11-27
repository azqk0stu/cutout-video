import unittest
from scripts.captions import build_caption_events

class CaptionTests(unittest.TestCase):
    def test_two_speakers_only_two_rows_during_overlap(self):
        source=[dict(start=10,end=13,speaker='A',text='質問'),dict(start=12,end=14,speaker='B',text='返答')]
        rows=build_caption_events(source,10,14)
        self.assertEqual(len(rows),3)
        self.assertTrue(rows[0].endswith('A：質問'))
        self.assertTrue(rows[1].endswith(r'A：質問\NB：返答'))
        self.assertIn('0:00:02.00,0:00:03.00',rows[1])
        self.assertTrue(rows[2].endswith('B：返答'))
        self.assertEqual(source[0]['start'],10)

    def test_boundary_same_speaker_and_unknown(self):
        touching=[dict(start=0,end=1,text='一'),dict(start=1,end=2,text='二')]
        self.assertTrue(all(r'\N' not in row for row in build_caption_events(touching,0,2)))
        same=[dict(start=0,end=2,speaker='A',text='一'),dict(start=1,end=3,speaker='A',text='二')]
        self.assertTrue(all(r'\N' not in row for row in build_caption_events(same,0,3)))
        unknown=[dict(start=0,end=3,text='一'),dict(start=1,end=3,text='二')]
        self.assertTrue(build_caption_events(unknown,1,2)[0].endswith(r'一\N二'))
        self.assertEqual(build_caption_events(touching,5,6),[])
