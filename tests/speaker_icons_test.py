import base64
from io import BytesIO
from pathlib import Path
import tempfile
import unittest
from PIL import Image
from scripts.speaker_icons import paste_speaker_icon
from scripts.pop_layout import draw_pop_background,pop_geometry

class SpeakerIconTests(unittest.TestCase):
    def icon(self):
        image=Image.new('RGB',(180,80),'#2477CC');buf=BytesIO();image.save(buf,format='PNG')
        return 'data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode()

    def test_round_crop_and_transparency(self):
        image=Image.new('RGB',(100,100),'white')
        paste_speaker_icon(image,self.icon(),50,50,30)
        self.assertEqual(image.getpixel((50,50)),(36,119,204))
        self.assertEqual(image.getpixel((20,20)),(255,255,255))
        for bad in ['https://example.com/icon.png','data:image/svg+xml;base64,AAAA','data:image/png;base64,@@@']:
            with self.assertRaises(ValueError):paste_speaker_icon(image,bad,50,50,30)

    def test_pop_frame_uses_correct_speaker_photo(self):
        edit=dict(start=0,end=3,title='アイコン',segments=[dict(start=0,end=3,text='字幕',speaker='A')],layout=dict(preset='radio-pop',speaker_order=['A','B'],speaker_icons={'A':self.icon()}))
        with tempfile.TemporaryDirectory() as directory:
            target=Path(directory)/'background.png'
            draw_pop_background(edit,1080,1920,target,['A','B'])
            image=Image.open(target);geometry=pop_geometry(1080,1920)
            ax,ay=geometry['portraits'][0];bx,by=geometry['portraits'][1]
            self.assertEqual(image.getpixel((round(ax*1080),round(ay*1920))),(36,119,204))
            self.assertEqual(image.getpixel((round(bx*1080),round(by*1920))),(255,255,255))
