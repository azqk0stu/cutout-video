import hashlib
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
from scripts.package_app import build_app,ROOT

class AppPackageTests(unittest.TestCase):
    def test_curated_bundle_is_self_contained_and_checksummed(self):
        with tempfile.TemporaryDirectory() as directory:
            path=build_app(Path(directory)/'app.zip','v0.1.0')
            with ZipFile(path) as archive:
                names=archive.namelist()
                self.assertEqual(len(names),10)
                self.assertFalse(any(name.endswith(('.mp3','.wav','.mp4','.json')) for name in names))
                html=archive.read('campus-voice/campus-voice-editor.html').decode()
                self.assertIn('data:font/ttf;base64,',html)
                self.assertIn('data:audio/mpeg;base64,',html)
                self.assertIn('data:audio/wav;base64,',html)
                self.assertNotIn('src="app.js"',html)
                self.assertIn('/blob/v0.1.0/',archive.read('campus-voice/はじめに.txt').decode())
                self.assertEqual(archive.read('campus-voice/licenses/CP_Revenge.ttf'),(ROOT/'web/fonts/CP_Revenge.ttf').read_bytes())
                for line in archive.read('campus-voice/SHA256SUMS.txt').decode().splitlines():
                    digest,name=line.split('  ',1)
                    self.assertEqual(hashlib.sha256(archive.read('campus-voice/'+name)).hexdigest(),digest)
