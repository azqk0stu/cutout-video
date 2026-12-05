"""Original synthesized loop beds. No third-party samples or recordings."""
from pathlib import Path

PRESETS={'pop':(112,[60,67,69,65]),'cafe':(88,[57,62,55,60]),'ambient':(72,[60,57,65,67])}


def create_bgm(preset,path):
    import numpy as np
    import wave
    if preset not in PRESETS:raise ValueError('BGMの種類が不正です')
    bpm,roots=PRESETS[preset];rate=22050;beat=60/bpm
    audio=np.zeros(round(16*beat*rate),dtype=np.float64)
    def note(midi,at,length,volume,soft=False):
        start=round(at*rate);size=min(round(length*rate),len(audio)-start)
        if size<=0:return
        t=np.arange(size)/rate;frequency=440*2**((midi-69)/12)
        envelope=np.minimum(1,t/.025)*np.minimum(1,(size/rate-t)/.08)
        if not soft:envelope*=np.exp(-t*3)
        tone=np.sin(2*np.pi*frequency*t)+.18*np.sin(2*np.pi*frequency*2*t)
        audio[start:start+size]+=volume*tone*envelope
    for bar,root in enumerate(roots):
        for step in [0,4,7]:note(root+step,bar*4*beat,4*beat,.055,True)
        if preset!='ambient':
            for tick in range(8):note(root+[12,16,19,16][tick%4],(bar*4+tick/2)*beat,.7*beat,.10 if preset=='pop' else .065)
            for tick in range(4):note(root-12,(bar*4+tick)*beat,.75*beat,.11)
    audio=np.clip(audio,-.9,.9)
    path=Path(path)
    with wave.open(str(path),'wb') as output:
        output.setnchannels(1);output.setsampwidth(2);output.setframerate(rate)
        output.writeframes((audio*32767).astype('<i2').tobytes())
    return path


def resolve_bgm(edit,uploaded,work):
    choice=edit.get('bgm')
    if choice is None:return uploaded  # Old editing JSON remains compatible.
    mode=choice.get('mode')
    if mode=='none':return None
    if mode=='builtin':return str(create_bgm(choice.get('id'),Path(work)/'builtin-bgm.wav'))
    if mode=='custom':
        if not uploaded:raise ValueError('自分のBGM音声を編集JSONと一緒に④で選択してください')
        expected=choice.get('filename')
        if expected and Path(uploaded).name!=expected:raise ValueError('編集画面で選んだBGMと同じファイルを④で選択してください')
        return uploaded
    raise ValueError('BGMの設定が不正です')
