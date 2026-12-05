from pathlib import Path
import tempfile
import unittest
import wave
import numpy as np
from scripts.sfx import build_sfx_track

class SfxTests(unittest.TestCase):
    def test_source_clock_onset_and_boundary_tail(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'effects.wav'
            build_sfx_track([{'id':'ping','time':10.5,'volume':.5}],10,12,path)
            with wave.open(str(path)) as audio:
                values=np.frombuffer(audio.readframes(audio.getnframes()),dtype='<i2')
            self.assertEqual(np.max(np.abs(values[:11025])),0)
            self.assertGreater(np.max(np.abs(values[11025:22050])),100)
            self.assertEqual(len(values),44100)
            build_sfx_track([{'id':'ping','time':9.8,'volume':.5}],10,12,path)
            with wave.open(str(path)) as audio:
                values=np.frombuffer(audio.readframes(1000),dtype='<i2')
            self.assertGreater(np.max(np.abs(values)),100)
            self.assertIsNone(build_sfx_track([{'id':'pop','time':1,'volume':.5}],10,12,path))
            with self.assertRaises(ValueError):build_sfx_track([{'id':'unknown','time':10,'volume':.5}],10,12,path)
