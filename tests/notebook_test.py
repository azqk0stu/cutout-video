"""Check executable notebook cells and exercise rendering without Colab/network."""
import ast
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import shutil

ROOT = Path(__file__).resolve().parents[1]
NB = json.loads((ROOT / 'notebooks/campus_voice.ipynb').read_text())

class NotebookTests(unittest.TestCase):
    def test_syntax(self):
        for cell in NB['cells']:
            if cell['cell_type'] != 'code': continue
            source = ''.join(cell['source'])
            source='\n'.join(line for line in source.splitlines() if not line.lstrip().startswith(('%','!')))
            ast.parse(source)

    def test_portable_editor_has_no_external_module(self):
        cell = next(c for c in NB['cells'] if 'portable-editor' in c.get('metadata', {}).get('tags', []))
        source = ''.join(cell['source'])
        tree = ast.parse(source)
        html = next(n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value.startswith('<!doctype'))
        self.assertNotIn('src="app.js"', html)
        self.assertNotIn("from './model.js'", html)
        self.assertIn('function validateProject', html)
        self.assertIn('切り抜きをつくる', html)

    def test_render_with_and_without_bgm(self):
        source = next(''.join(c['source']) for c in NB['cells'] if c['cell_type']=='code' and 'render' in c.get('metadata',{}).get('tags',[]))
        source = source.replace('(1080,1920)', '(180,320)')
        class Files:
            def download(self, name):
                assert Path(name).stat().st_size > 0
                shutil.copy2(name,'clip.mp4')
                shutil.copy2(Path(name).parent/'captions.ass','captions.ass')
        previous = Path.cwd()
        with tempfile.TemporaryDirectory() as directory:
            try:
                os.chdir(directory)
                subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=duration=3','audio.wav'],check=True)
                for bgm in [None, 'audio.wav']:
                    scope = dict(Path=Path, subprocess=subprocess, math=math, files=Files(),audio_path=Path('audio.wav'),bgm=bgm,
                        edit={'start':0.5,'end':2.5,'format':'vertical','bgm_volume':0.12,'segments':[{'start':0,'end':3,'text':'日本語\n字幕テスト','speaker':'A'}]})
                    exec(compile(source,'render-cell','exec'),scope)
                    result = subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','json','clip.mp4'],capture_output=True,text=True,check=True)
                    self.assertAlmostEqual(float(json.loads(result.stdout)['format']['duration']),2,delta=.15)
                    self.assertIn(r'日本語\N字幕テスト',Path('captions.ass').read_text())
            finally: os.chdir(previous)

    def test_late_clip_mp3_seek_and_subtitle_origin(self):
        import numpy as np
        source=next(''.join(c['source']) for c in NB['cells'] if 'render' in c.get('metadata',{}).get('tags',[]))
        source=source.replace('(1080,1920)','(180,320)')
        class Files:
            def download(self,name):
                shutil.copy2(name,'clip.mp4')
                shutil.copy2(Path(name).parent/'captions.ass','captions.ass')
        previous=Path.cwd()
        with tempfile.TemporaryDirectory() as directory:
            try:
                os.chdir(directory)
                # Known event at 665.5s, then cut from exactly 665s.
                subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=440:sample_rate=8000:duration=2','-af','adelay=665500','input.wav'],check=True)
                subprocess.run(['ffmpeg','-v','error','-i','input.wav','-q:a','5','input.mp3'],check=True)
                edit=dict(start=665,end=667,format='vertical',bgm_volume=.12,segments=[dict(start=664.7,end=665.7,text='境界字幕')])
                scope=dict(Path=Path,math=math,subprocess=subprocess,files=Files(),audio_path=Path('input.mp3'),bgm=None,edit=edit)
                exec(compile(source,'render-late-clip','exec'),scope)
                decoded=subprocess.run(['ffmpeg','-v','error','-i','clip.mp4','-vn','-ar','8000','-ac','1','-f','f32le','-'],capture_output=True,check=True).stdout
                samples=np.frombuffer(decoded,dtype=np.float32)
                self.assertLess(float(np.sqrt(np.mean(samples[800:2400]**2))),.01)
                self.assertGreater(float(np.sqrt(np.mean(samples[5600:7200]**2))),.02)
                self.assertIn('0:00:00.00,0:00:00.70',Path('captions.ass').read_text())
            finally:os.chdir(previous)

if __name__=='__main__': unittest.main()

class AnalysisJsonTests(unittest.TestCase):
    def test_generated_analysis_save_accepts_numpy_values(self):
        import numpy as np
        source=next(''.join(c['source']) for c in NB['cells'] if 'analysis' in c.get('metadata',{}).get('tags',[]))
        tree=ast.parse(source)
        converter=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='json_convert')
        save=next(n for n in tree.body if isinstance(n,ast.Expr) and isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Attribute) and n.value.func.attr=='write_text' and isinstance(n.value.func.value,ast.Call) and n.value.func.value.args and isinstance(n.value.func.value.args[0],ast.Constant) and n.value.func.value.args[0].value=='analysis.json')
        project={'candidates':[{'clean_end':np.bool_(True),'score':np.float32(.5)}], 'analysis':{'count':np.int64(2),'vector':np.array([1,2])}}
        previous=Path.cwd()
        with tempfile.TemporaryDirectory() as directory:
            try:
                os.chdir(directory)
                scope=dict(Path=Path,json=json,project=project)
                exec(compile(ast.Module(body=[converter,save],type_ignores=[]),'analysis-save','exec'),scope)
                saved=json.loads(Path('analysis.json').read_text(encoding='utf-8'))
                self.assertIs(saved['candidates'][0]['clean_end'],True)
                self.assertEqual(saved['analysis'],{'count':2,'vector':[1,2]})
                with self.assertRaises(TypeError):scope['json_convert'](object())
            finally:os.chdir(previous)
