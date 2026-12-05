import unittest
from scripts.laughter import merge_laughter_windows
from scripts.radio_layout import radio_speakers,radio_caption_events
from scripts.pop_layout import pop_caption_events
from scripts.captions import build_caption_events

class LaughterTests(unittest.TestCase):
    def test_threshold_merge_and_no_speaker_attribution(self):
        result=merge_laughter_windows([(0,4,.7),(2,6,.8),(8,12,.2),(14,16,.6)])
        self.assertEqual([(s['start'],s['end']) for s in result],[(0,6),(14,16)])
        self.assertEqual(result[0]['text'],'(笑い声)')
        self.assertEqual(result[0]['speaker'],'')
        self.assertTrue(result[0]['needs_review'])
        self.assertEqual(merge_laughter_windows([(0,1,float('nan'))]),[])

    def test_sound_event_does_not_create_third_speaker(self):
        events=merge_laughter_windows([(1,3,.8)])
        edit={'start':0,'end':4,'segments':[{'start':0,'end':4,'speaker':'A','text':'会話'},{'start':0,'end':4,'speaker':'B','text':'返答'}]+events,'layout':{'speaker_order':['A','B']}}
        self.assertEqual(radio_speakers(edit),['A','B'])
        for generate in [radio_caption_events,pop_caption_events]:
            self.assertNotIn('笑い声',''.join(generate(edit,1080,1920,['A','B'])))
        self.assertIn('(笑い声)',''.join(build_caption_events(events,0,4)))
