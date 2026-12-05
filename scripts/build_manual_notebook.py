"""Present the manual HTML/JSON workflow as five Colab form cells."""
import json
import re
from pathlib import Path
root=Path(__file__).resolve().parents[1]
nb=json.loads((root/'notebooks/templates/campus_voice_manual.ipynb').read_text())
cells=nb['cells']
def text(index):return ''.join(cells[index]['source'])
def tagged(tag):return ''.join(next(c['source'] for c in cells if tag in c.get('metadata',{}).get('tags',[])))
def md(s):return dict(cell_type='markdown',metadata={},source=s.splitlines(True))
def code(title,s,tags):return dict(cell_type='code',metadata={'cellView':'form','tags':tags},execution_count=None,outputs=[],source=('#@title '+title+'\n'+s).splitlines(True))
analysis=text(6)+'\n'+tagged('speaker-diarization')+'\n'+tagged('candidate-ranking')
settings='''MODEL_CHOICE = "auto" #@param ["auto", "large-v3", "large-v3-turbo", "medium", "small"]
DEVICE_CHOICE = "auto" #@param ["auto", "cuda", "cpu"]
VOCABULARY = "" #@param {type:"string"}
REUSE_TRANSCRIPT = True #@param {type:"boolean"}
TEST_SECONDS = 0 #@param [0, 180] {type:"raw"}
SPEAKER_COUNT = "不明（自動推定）" #@param ["不明（自動推定）", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10"]
NUM_SPEAKERS = 0 if SPEAKER_COUNT == "不明（自動推定）" else int(SPEAKER_COUNT)
CANDIDATE_COUNT = 10 #@param {type:"slider", min:5, max:10, step:1}
RUN_SPEAKER_DIARIZATION = True #@param {type:"boolean"}
RUN_LAUGHTER_DETECTION = True #@param {type:"boolean"}
USE_TOPIC_ANALYSIS = True #@param {type:"boolean"}
if TEST_SECONDS not in (0,180) or not 0 <= NUM_SPEAKERS <= 10 or not 5 <= CANDIDATE_COUNT <= 10:
    raise ValueError('解析範囲・出演人数・候補数を確認してください')
'''
for name in ['MODEL_CHOICE','DEVICE_CHOICE','VOCABULARY','REUSE_TRANSCRIPT','TEST_SECONDS','NUM_SPEAKERS','CANDIDATE_COUNT','RUN_SPEAKER_DIARIZATION','USE_TOPIC_ANALYSIS','RUN_LAUGHTER_DETECTION']:
 analysis=re.sub(r'^'+name+r'\s*=.*\n','',analysis,flags=re.MULTILINE)
nb['cells']=[
 md('# Campus Voice\n**Colabで解析 → HTMLで編集 → Colabで動画生成**\n\n上から①〜⑤の順に実行します。編集はPCで開くHTML画面で行います。最初にGPUを選ぶ場合は「ランタイム → ランタイムのタイプを変更 → T4 GPU」。無料枠の割当・処理時間は保証されません。'),
 md('## ① 準備\n最初に1回実行します。再起動を求められたら「セッションを再起動」し、②から続けてください。'),
 code('① 必要なものを準備',text(1),['setup']),
 md('## ② 編集画面を保存して、元音声をアップロード\n実行すると編集画面（campus-voice-editor.html）がPCへ保存されます。続いて表示されるファイル選択で、元のラジオ音声を1本アップロードしてください。ここでは解析JSONや編集JSONではなく、元のMP3などの音声を選びます。'),
 code('② 編集画面を保存して、元音声をアップロード',tagged('portable-editor')+'\n'+text(4),['portable-editor','materials']),
 md('## ③ 解析する\n**SPEAKER_COUNT（出演人数）**は「不明（自動推定）」または分かっている人数を選択。自動推定は誤ることがあるためHTMLで確認してください。固有名詞（VOCABULARY）を設定して実行。autoはGPUならlarge-v3-turbo、CPUならsmall。精度優先ならGPUでlarge-v3を選べます。文字起こし・話者推定・候補作成をまとめて行います。RUN_LAUGHTER_DETECTIONは笑い声検出（時間がかかります）。結果はHTMLで確認してください。解析範囲は **0＝全編／180＝冒頭3分**。完了するとanalysis.jsonがダウンロードされます。'),
 code('③ 音声から候補を作る',settings+'\n'+analysis,['analysis']),
 md('## HTMLで編集する\nここでColabからPCの編集画面へ移ります。\n\n1. ②で保存した **campus-voice-editor.html** を開く。\n2. **analysis.json** と **元MP3** を読み込む。\n3. 要約・選出理由を見て試聴し、範囲・字幕・話者名を修正。\n4. **「Colab用の編集JSONを保存」** でclip-edit.jsonを取得。\n\n再開用には「作業全体を保存」も押してください。'),
 md('## ④ 編集データを選ぶ\nHTMLで保存した **clip-edit.json** を選択。同梱BGMなら編集JSONだけでOK。「自分のBGM」の場合は、その音声も一緒に選びます。analysis.jsonや作業全体のJSONはここでは使いません。'),
 code('④ 編集JSONと任意のBGMを選ぶ',text(11),['edit-upload']),
 md('## ⑤ 動画を作る\n実行して完成MP4を保存します。**2本目はHTMLで別の範囲を編集し、④⑤だけ繰り返します。**'),
 code('⑤ MP4を作って保存',text(13),['render']),
 md('### 終了するとき\n元音声・HTML・作業全体のJSON・完成MP4をPCへ保存してください。Colabの一時ファイルは接続終了で消えることがあります。元音声はColabへ送られます。Driveへの自動保存はしません。')]
nb['metadata']['colab']['name']='Campus Voice — 5ステップ'
(root/'notebooks/campus_voice.ipynb').write_text(json.dumps(nb,ensure_ascii=False,indent=2)+'\n')
print('Built five-step manual notebook')
