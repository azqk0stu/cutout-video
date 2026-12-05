"""Build a curated user bundle; never scan a workspace for user media or JSON."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
ROOT=Path(__file__).resolve().parents[1]


def build_app(output,version):
    if not version or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-_' for c in version):
        raise ValueError('版名は英数字・ハイフン・ピリオド・下線で指定してください')
    notebook=(ROOT/'notebooks/campus_voice.ipynb').read_bytes()
    nb=json.loads(notebook)
    source=''.join(next(c['source'] for c in nb['cells'] if 'portable-editor' in c.get('metadata',{}).get('tags',[])))
    html=next(n.value for n in ast.walk(ast.parse(source)) if isinstance(n,ast.Constant) and isinstance(n.value,str) and n.value.startswith('<!doctype'))
    entries={
        'campus-voice-editor.html':html.encode('utf-8'),
        'campus_voice.ipynb':notebook,
        'はじめに.txt':(ROOT/'docs/APP_GUIDE.txt').read_text().replace('@VERSION@',version).encode('utf-8'),
        'VERSION.txt':(version+'\n').encode('utf-8'),
    }
    for name in ['CP_Revenge.ttf','CP_Revenge-readme.txt','CP_Revenge-guidelines.txt','README.md']:
        entries['licenses/'+name]=(ROOT/'web/fonts'/name).read_bytes()
    entries['licenses/original-audio.txt']=((ROOT/'web/bgm/README.txt').read_text()+'\n'+(ROOT/'web/sfx/README.txt').read_text()).encode('utf-8')
    entries['SHA256SUMS.txt']=('\n'.join(hashlib.sha256(data).hexdigest()+'  '+name for name,data in sorted(entries.items()))+'\n').encode('utf-8')
    output=Path(output);output.parent.mkdir(parents=True,exist_ok=True)
    with ZipFile(output,'w',ZIP_DEFLATED) as archive:
        for name,data in entries.items():archive.writestr('campus-voice/'+name,data)
    return output


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,default=ROOT.parent/'campus-voice-app.zip')
    parser.add_argument('--version',default='development')
    args=parser.parse_args();print(build_app(args.output,args.version))
