import ast
import base64
import hashlib
import json
from pathlib import Path
import re
import tempfile
import unittest
from PIL import Image,ImageFont
from scripts.pop_layout import pop_font_path,pop_geometry,draw_pop_background,pop_caption_events,CP_FONT_SHA256

ROOT=Path(__file__).resolve().parents[1]

class PopLayoutTests(unittest.TestCase):
    def edit(self):
        return dict(start=0,end=5,title='タイトル',layout=dict(preset='radio-pop',program_name='ラジオ名',episode_date='日程'),segments=[dict(start=0,end=4,speaker='A',text='話者Aの文字起こし'),dict(start=1,end=5,speaker='B',text='話者Bの文字起こし')])

    def test_original_font_and_single_html_embedding(self):
        path=pop_font_path()
        self.assertEqual(hashlib.sha256(Path(path).read_bytes()).hexdigest(),CP_FONT_SHA256)
        self.assertEqual(ImageFont.truetype(path,30).getname()[0],'CP_Revenge')
        nb=json.loads((ROOT/'notebooks/campus_voice.ipynb').read_text())
        cell=next(c for c in nb['cells'] if 'portable-editor' in c.get('metadata',{}).get('tags',[]))
        html=next(n.value for n in ast.walk(ast.parse(''.join(cell['source']))) if isinstance(n,ast.Constant) and isinstance(n.value,str) and n.value.startswith('<!doctype'))
        match=re.search('data:font/ttf;base64,([A-Za-z0-9+/=]+)',html)
        self.assertIsNotNone(match)
        self.assertEqual(hashlib.sha256(base64.b64decode(match[1])).hexdigest(),CP_FONT_SHA256)

    def test_alternating_white_bubbles_and_timing(self):
        geometry=pop_geometry(1080,1920)
        self.assertLess(geometry['portraits'][0][0],geometry['boxes'][0][0])
        self.assertGreater(geometry['portraits'][1][0],geometry['boxes'][1][2])
        self.assertLess(geometry['boxes'][0][3]+.02,geometry['boxes'][1][1])
        events=pop_caption_events(self.edit(),1080,1920,['A','B'])
        overlap=[line for line in events if '0:00:01.00,0:00:04.00' in line]
        self.assertTrue(any('話者Aの文字起こし' in line for line in overlap))
        self.assertTrue(any('話者Bの文字起こし' in line for line in overlap))
        self.assertTrue(any(r'\1c&HFFFFFF&' in line for line in overlap))
        self.assertTrue(any(r'\fnCP_Revenge' in line for line in overlap))

    def test_reference_background_all_sizes(self):
        with tempfile.TemporaryDirectory() as directory:
            for w,h in [(1080,1920),(1080,1080),(1920,1080)]:
                path=Path(directory)/'frame.png'
                draw_pop_background(self.edit(),w,h,path,['A','B'])
                image=Image.open(path)
                self.assertEqual(image.size,(w,h))
                self.assertEqual(image.getpixel((0,0)),(255,255,255))
                self.assertGreater(image.getpixel((w//2,h//2))[0],240)
