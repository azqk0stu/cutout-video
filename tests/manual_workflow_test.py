"""Check the combined analysis honors form settings without external models."""
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import types
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]

class ManualWorkflowTests(unittest.TestCase):
    def test_combined_analysis_preserves_form_choices(self):
        nb=json.loads((ROOT/'notebooks/campus_voice.ipynb').read_text())
        codes=[c for c in nb['cells'] if c['cell_type']=='code']
        self.assertEqual(len(codes),5)
        source=''.join(next(c['source'] for c in codes if 'analysis' in c['metadata']['tags']))
        source=source.replace('RUN_LAUGHTER_DETECTION = True','RUN_LAUGHTER_DETECTION = False').replace('RUN_SPEAKER_DIARIZATION = True','RUN_SPEAKER_DIARIZATION = False').replace('USE_TOPIC_ANALYSIS = True','USE_TOPIC_ANALYSIS = False').replace('CANDIDATE_COUNT = 10','CANDIDATE_COUNT = 5')
        options_used=[]
        class Model:
            def __init__(self,*args,**kwargs):pass
            def transcribe(self,*args,**kwargs):
                options_used.append(kwargs)
                return [types.SimpleNamespace(start=i*5,end=i*5+4,text='会話です。') for i in range(12)],None
        class Files:
            def __init__(self):self.downloads=[]
            def download(self,name):self.downloads.append(name)
        files=Files()
        scope=dict(Path=Path,json=json,subprocess=subprocess,math=math,files=files,audio_path=Path('radio.mp3'))
        # Redirect notebook checkpoint writes without changing the process cwd.
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            def local_path(name):return Path(directory)/name
            scope['Path']=local_path
            scope['audio_path']=Path(directory)/'radio.mp3'
            scope['audio_path'].write_bytes(b'fake audio')
            with patch.dict(sys.modules,{'faster_whisper':types.SimpleNamespace(WhisperModel=Model),'ctranslate2':types.SimpleNamespace(get_cuda_device_count=lambda:0)}),patch('shutil.which',return_value=None):
                previous=Path.cwd()
                try:
                    os.chdir(directory)
                    exec(compile(source,'combined-analysis','exec'),scope)
                finally:os.chdir(previous)
            project=json.loads((Path(directory)/'analysis.json').read_text())
            self.assertFalse(project['analysis']['speaker_diarization'])
            self.assertFalse(project['analysis']['topic_analysis'])
            self.assertEqual(project['analysis']['test_seconds'],0)
            self.assertLessEqual(len(project['candidates']),5)
            self.assertTrue(project['candidates'][0]['summary'])
            self.assertIn('analysis.json',files.downloads)
            self.assertTrue(options_used[0]['word_timestamps'])
