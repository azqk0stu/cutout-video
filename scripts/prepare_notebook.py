"""Embed the current static editor into the Colab notebook for a no-deploy trial."""
import json
import base64
from pathlib import Path
root = Path(__file__).resolve().parents[1]
path = root / 'notebooks/templates/campus_voice_manual.ipynb'
nb = json.loads(path.read_text())
html = (root / 'web/index.html').read_text()
css = (root / 'web/style.css').read_text()
font_data=base64.b64encode((root / 'web/fonts/CP_Revenge.ttf').read_bytes()).decode('ascii')
css=css.replace('url("fonts/CP_Revenge.ttf")','url("data:font/ttf;base64,'+font_data+'")')
model = (root / 'web/model.js').read_text().replace('export function', 'function')
app = (root / 'web/app.js').read_text().replace("import {validateProject,exportEdit,exportSubtitles} from './model.js';", '')
for name in ['pop','cafe','ambient']:
    encoded=base64.b64encode((root/'web/bgm'/f'{name}.mp3').read_bytes()).decode('ascii')
    html=html.replace(f'bgm/{name}.mp3', 'data:audio/mpeg;base64,'+encoded)
for name in ['ping','pop','drum']:
    encoded=base64.b64encode((root/'web/sfx'/f'{name}.wav').read_bytes()).decode('ascii')
    html=html.replace(f'sfx/{name}.wav','data:audio/wav;base64,'+encoded)
html = html.replace('<link rel="stylesheet" href="style.css">', '<style>'+css+'</style>')
html = html.replace('<script type="module" src="app.js"></script>', '<script type="module">'+model+'\n'+app+'</script>')
cell = {'cell_type':'code','metadata':{'tags':['portable-editor']},'execution_count':None,'outputs':[], 'source': ('# Cloudflare公開前でも使える、単体の編集画面です。\nfrom pathlib import Path\nfrom google.colab import files\nPath("campus-voice-editor.html").write_text('+repr(html)+', encoding="utf-8")\nfiles.download("campus-voice-editor.html")\n').splitlines(True)}
nb['cells'] = [c for c in nb['cells'] if 'portable-editor' not in c.get('metadata',{}).get('tags',[])]
nb['cells'].insert(2,cell)
# Keep the ranking implementation executable without repository downloads in Colab.
algorithm = (root / 'scripts/candidates.py').read_text() + '\n' + (root / 'scripts/laughter.py').read_text()
for candidate_cell in nb['cells']:
    if 'candidate-ranking' in candidate_cell.get('metadata', {}).get('tags', []):
        source = ''.join(candidate_cell['source'])
        marker = '# 候補だけ再計算する場合は、このセルから実行します。'
        source = source[source.index(marker):]
        candidate_cell['source'] = (algorithm + '\n' + source).splitlines(True)
for speaker_cell in nb['cells']:
    if 'speaker-diarization' in speaker_cell.get('metadata', {}).get('tags', []):
        source = ''.join(speaker_cell['source'])
        marker = '# 話者を自動で推定します。'
        source = source[source.index(marker):]
        speaker_cell['source'] = ((root / 'scripts/speakers.py').read_text() + '\n' + source).splitlines(True)
for transcription_cell in nb['cells']:
    if 'transcription' in transcription_cell.get('metadata', {}).get('tags', []):
        source = ''.join(transcription_cell['source'])
        marker = '# 全編0、短い確認は180。'
        source = source[source.index(marker):]
        transcription_cell['source'] = ((root / 'scripts/transcription.py').read_text() + '\n' + source).splitlines(True)
for render_cell in nb['cells']:
    if 'caption-renderer' in render_cell.get('metadata', {}).get('tags', []):
        modules = []
        for module in ['captions', 'sfx', 'bgm', 'speaker_icons', 'layout_edit', 'radio_layout', 'pop_layout', 'render_clip']:
            code = (root / 'scripts' / (module + '.py')).read_text()
            modules.append('\n'.join(line for line in code.splitlines() if not line.startswith('from scripts.')))
        run = "output_path = render_clip(audio_path, edit, bgm)\nfiles.download(str(output_path))\n"
        render_cell['source'] = ('\n\n'.join(modules) + '\n' + run).splitlines(True)
path.write_text(json.dumps(nb, ensure_ascii=False, indent=2)+'\n')

# Publish the five-step presentation without changing the handoff format.
import runpy
runpy.run_path(str(root / "scripts/build_manual_notebook.py"))
