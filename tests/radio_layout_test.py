from pathlib import Path
import tempfile
import unittest
from PIL import Image
from scripts.radio_layout import draw_radio_background,radio_caption_events,radio_speakers,RADIO_COLORS,fit_text,font_path,radio_geometry

class RadioLayoutTests(unittest.TestCase):
    def edit(self):
        return dict(start=10,end=14,title='番組タイトル',layout=dict(preset='radio-purple',program_name='番組',episode_date='2026-11-27',speaker_order=['A','B']),segments=[dict(start=10,end=13,speaker='A',text='こんにちは'),dict(start=12,end=14,speaker='B',text='はい')])

    def test_light_background_dimensions_and_simultaneous_events(self):
        edit=self.edit();names=radio_speakers(edit)
        with tempfile.TemporaryDirectory() as directory:
            for width,height in [(1080,1920),(1080,1080),(1920,1080)]:
                path=Path(directory)/'background.png'
                draw_radio_background(edit,width,height,path,names)
                image=Image.open(path)
                self.assertEqual(image.size,(width,height))
                self.assertGreater(min(image.getpixel((0,0))),220)
                events=radio_caption_events(edit,width,height,names)
                overlap=[line for line in events if '0:00:02.00,0:00:03.00' in line]
                self.assertTrue(any('こんにちは' in line for line in overlap))
                self.assertTrue(any('はい' in line for line in overlap))
                self.assertTrue(any(r'\1c&H7F2D87&' in line for line in events))

    def test_text_fit_and_speaker_constraints(self):
        edit=self.edit();edit['layout']['speaker_order']=['B','A']
        self.assertEqual(radio_speakers(edit),['B','A'])
        only_b=dict(edit,segments=[edit['segments'][1]])
        self.assertEqual(radio_speakers(only_b),['B','A'])
        edit['segments'].append(dict(start=10,end=11,speaker='C',text='三人目'))
        with self.assertRaisesRegex(ValueError,'2人用'):radio_speakers(edit)
        rows,size=fit_text('字幕を読みやすく折り返します',(400,160),font_path(),50)
        self.assertEqual(''.join(rows),'字幕を読みやすく折り返します')
        self.assertLessEqual(len(rows)*size*1.3,160)

    def test_palette_contrast(self):
        def luminance(color):
            vals=[int(color[i:i+2],16)/255 for i in (1,3,5)]
            vals=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in vals]
            return sum(a*b for a,b in zip(vals,[.2126,.7152,.0722]))
        for front,back in [('text','fill_a'),('text','fill_b'),('ink','background')]:
            a,b=sorted([luminance(RADIO_COLORS[front]),luminance(RADIO_COLORS[back])])
            self.assertGreater((b+.05)/(a+.05),4.5)

    def test_cards_and_tails_do_not_overlap(self):
        for width,height in [(1080,1920),(1080,1080),(1920,1080)]:
            geometry=radio_geometry(width,height)
            a,b=geometry['boxes']
            self.assertTrue(a[2]<b[0] or b[2]<a[0] or a[3]<b[1] or b[3]<a[1])
            for box,text in zip(geometry['boxes'],geometry['texts']):
                self.assertGreater((box[2]-box[0])*width/((box[3]-box[1])*height),2.5)
                self.assertTrue(box[0]<text[0]<text[2]<box[2])
                self.assertTrue(box[1]<text[1]<text[3]<box[3])
            # Tails and outlines keep clear of portraits, other cards and footer.
            self.assertGreater(a[1]-.025,geometry['names'][0][3]+.02)
            self.assertLess(b[3]+.025,geometry['footer'][1]-.02)
