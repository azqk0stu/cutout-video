import unittest
from scripts.layout_edit import apply_layout_offsets
from scripts.pop_layout import pop_geometry,pop_caption_events
from scripts.radio_layout import radio_geometry

class LayoutEditTests(unittest.TestCase):
    def test_moves_group_and_caption_together_without_mutating_preset(self):
        original=pop_geometry(1080,1920)
        edit={'start':0,'end':3,'segments':[{'start':0,'end':3,'text':'字幕','speaker':'A'}],'layout':{'offsets':{'subtitleA':{'x':-.03,'y':.05},'speakerA':{'x':.02,'y':.03}}}}
        moved=apply_layout_offsets(original,edit,1080,1920,True)
        self.assertAlmostEqual(moved['boxes'][0][1],original['boxes'][0][1]+.05)
        self.assertAlmostEqual(moved['texts'][0][1],original['texts'][0][1]+.05)
        self.assertAlmostEqual(moved['names'][0][1],original['names'][0][1]+.03)
        self.assertAlmostEqual(moved['portraits'][0][1],original['portraits'][0][1]+.03)
        self.assertEqual(original,pop_geometry(1080,1920))
        shifted=pop_caption_events(edit,1080,1920,['A'])
        edit['layout']['offsets']={}
        self.assertNotEqual(shifted,pop_caption_events(edit,1080,1920,['A']))

    def test_frame_clamp_legacy_and_bad_offsets(self):
        for width,height in [(1080,1920),(1080,1080),(1920,1080)]:
            original=radio_geometry(width,height)
            self.assertEqual(apply_layout_offsets(original,{},width,height),original)
            moved=apply_layout_offsets(original,{'layout':{'offsets':{'footer':{'x':.2,'y':.2}}}},width,height)
            self.assertLessEqual(moved['footer'][2],1)
            self.assertLessEqual(moved['footer'][3],1)
        for offsets in [{'title':{'x':float('nan')}},{'title':{'x':.3}},{'unknown':{}}]:
            with self.assertRaises(ValueError):apply_layout_offsets(original,{'layout':{'offsets':offsets}},width,height)
