import json
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import patch
from scripts.transcription import transcribe_audio

class TranscriptionTests(unittest.TestCase):
    def test_auto_gpu_lazy_failure_cpu_and_hints(self):
        calls=[];logs=[]
        class Model:
            def __init__(self,name,**kwargs):self.device=kwargs['device'];calls.append((name,kwargs))
            def transcribe(self,path,**kwargs):
                self.options=kwargs
                def stream():
                    if self.device=='cuda':
                        yield types.SimpleNamespace(start=0,end=1,text='未完のGPU結果')
                        raise RuntimeError('libcublas.so.12 not found')
                    yield types.SimpleNamespace(start=1,end=2,text='CPU結果')
                return stream(),None
        with tempfile.TemporaryDirectory() as directory,patch('scripts.transcription.prepare_cuda_libraries'):
            audio=Path(directory)/'audio.wav';audio.write_bytes(b'audio')
            checkpoint=Path(directory)/'checkpoint.json'
            result,engine=transcribe_audio(audio,vocabulary='学園祭、出演者',checkpoint_path=checkpoint,factory=Model,gpu_available=True,report=logs.append)
            self.assertEqual([s['text'] for s in result],['CPU結果'])
            self.assertEqual(calls[0][0],'large-v3-turbo')
            self.assertEqual(calls[-1][0],'small')
            self.assertEqual(engine['device'],'cpu')
            self.assertTrue(json.loads(checkpoint.read_text())['complete'])
            again,meta=transcribe_audio(audio,vocabulary='学園祭、出演者',checkpoint_path=checkpoint,factory=lambda *a,**k:self.fail('should reuse'),gpu_available=True,report=logs.append)
            self.assertTrue(meta['reused'])

    def test_prompt_options_and_no_reuse_after_audio_change(self):
        options=[]
        class Model:
            def __init__(self,*args,**kwargs):pass
            def transcribe(self,path,**kwargs):
                options.append(kwargs)
                return iter([types.SimpleNamespace(start=0,end=2,text='字幕')]),None
        with tempfile.TemporaryDirectory() as directory:
            audio=Path(directory)/'audio';audio.write_bytes(b'a')
            checkpoint=Path(directory)/'cache.json'
            for content in (b'a',b'b'):
                audio.write_bytes(content)
                transcribe_audio(audio,model_choice='small',vocabulary='商品名、学内用語',checkpoint_path=checkpoint,factory=Model,gpu_available=False,report=lambda _:None)
            self.assertEqual(len(options),2)
            self.assertEqual(options[0]['hotwords'],'商品名 学内用語')
            self.assertTrue(options[0]['word_timestamps'])
            self.assertFalse(options[0]['condition_on_previous_text'])
            self.assertEqual(options[0]['temperature'],0)

    def test_unrelated_errors_do_not_get_hidden_as_gpu_failure(self):
        class Model:
            def __init__(self,*args,**kwargs):raise ValueError('bad input')
        with tempfile.TemporaryDirectory() as directory:
            audio=Path(directory)/'audio';audio.write_bytes(b'a')
            with self.assertRaisesRegex(ValueError,'bad input'):
                transcribe_audio(audio,factory=Model,gpu_available=False,checkpoint_path=Path(directory)/'cache',report=lambda _:None)
