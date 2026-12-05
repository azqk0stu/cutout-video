from pathlib import Path
import tempfile
import unittest
import wave
from scripts.bgm import PRESETS,create_bgm,resolve_bgm

class BgmTests(unittest.TestCase):
    def test_three_original_beds_and_selection(self):
        with tempfile.TemporaryDirectory() as directory:
            for name in PRESETS:
                path=create_bgm(name,Path(directory)/f'{name}.wav')
                with wave.open(str(path)) as audio:
                    self.assertEqual(audio.getnchannels(),1)
                    self.assertGreater(audio.getnframes()/audio.getframerate(),8)
                    self.assertGreater(len(set(audio.readframes(3000))),20)
                generated=resolve_bgm({'bgm':{'mode':'builtin','id':name}},None,directory)
                self.assertTrue(Path(generated).exists())
            self.assertIsNone(resolve_bgm({'bgm':{'mode':'none'}},'wrong.mp3',directory))
            self.assertEqual(resolve_bgm({},'legacy.mp3',directory),'legacy.mp3')
            self.assertEqual(resolve_bgm({'bgm':{'mode':'custom','filename':'own.mp3'}},'own.mp3',directory),'own.mp3')
            for edit,upload in [({'mode':'custom'},None),({'mode':'builtin','id':'unknown'},None),({'mode':'custom','filename':'one.mp3'},'two.mp3')]:
                with self.assertRaises(ValueError):resolve_bgm({'bgm':edit},upload,directory)
