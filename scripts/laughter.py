"""Optional AudioSet laughter detection; timestamps are coarse window estimates."""
import math


def merge_laughter_windows(windows, threshold=.5):
    events=[]
    for start,end,score in sorted(windows):
        if not all(math.isfinite(float(v)) for v in (start,end,score)) or end<=start or score<threshold:
            continue
        if events and start<=events[-1]['end']:
            events[-1]['end']=max(events[-1]['end'],float(end))
            events[-1]['confidence']=max(events[-1]['confidence'],float(score))
        else:
            events.append(dict(start=float(start),end=float(end),text='(笑い声)',speaker='',event='laughter',confidence=float(score),needs_review=True))
    return events


def detect_laughter(audio_path, threshold=.5):
    """AST AudioSet model, 4s windows every 2s; no speaker attribution."""
    import subprocess
    import tempfile
    from pathlib import Path
    import numpy as np
    import torch
    from transformers import AutoFeatureExtractor, AutoModelForAudioClassification
    model_id='MIT/ast-finetuned-audioset-10-10-0.4593'
    print('笑い声検出モデルを準備しています（初回はダウンロードします）。')
    extractor=AutoFeatureExtractor.from_pretrained(model_id)
    model=AutoModelForAudioClassification.from_pretrained(model_id).eval()
    # Keep this model on CPU so transcription/diarization GPU allocations cannot collide.
    labels={'laughter','giggle','snicker','belly laugh','chuckle, chortle','baby laughter'}
    indices=[int(i) for i,name in model.config.id2label.items() if name.lower().strip() in labels]
    if not indices:raise ValueError('モデルの笑い声ラベルを確認できません')
    windows=[]
    with tempfile.TemporaryDirectory() as directory:
        pcm=Path(directory)/'voice.f32'
        subprocess.run(['ffmpeg','-y','-v','error','-i',str(audio_path),'-vn','-ar','16000','-ac','1','-f','f32le',str(pcm)],check=True)
        audio=np.memmap(pcm,dtype='float32',mode='r')
        try:
            total=len(audio)/16000
            for number,start in enumerate(range(0,len(audio),32000)):
                clip=np.array(audio[start:start+64000])
                if len(clip)<1600:break
                inputs=extractor(clip,sampling_rate=16000,return_tensors='pt')
                with torch.inference_mode():
                    scores=model(**inputs).logits.sigmoid()[0]
                score=float(scores[indices].max().item())
                if score>=threshold:windows.append((start/16000,min(total,start/16000+4),score))
                if number%25==0:print(f'笑い声検出: {min(total,start/16000+4):.0f}/{total:.0f}秒')
        finally:del audio
    del model
    return merge_laughter_windows(windows,threshold)
