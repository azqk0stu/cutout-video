"""Free local Whisper inference, lazy GPU failure recovery and completed-result reuse."""
import ctypes
import gc
import hashlib
import json
from pathlib import Path
import sys


def prepare_cuda_libraries():
    # CUDA wheels are optional. Preload by absolute path without replacing system files.
    roots=[Path(p)/'nvidia' for p in sys.path if p]
    pending=[]
    for root in roots:
        if root.is_dir():
            for name in ('cublas','cudnn'):
                pending.extend(sorted((root/name/'lib').glob('*.so.*')))
    for _ in range(3):
        failed=[]
        for path in pending:
            try:ctypes.CDLL(str(path),mode=ctypes.RTLD_GLOBAL)
            except OSError:failed.append(path)
        if not failed or len(failed)==len(pending):break
        pending=failed


def transcribe_audio(source_path, model_choice='auto', device_choice='auto', vocabulary='', reuse=True,
                     checkpoint_path='transcript-checkpoint.json', report=print, factory=None, gpu_available=None):
    if model_choice not in ('auto','large-v3','large-v3-turbo','medium','small'):
        raise ValueError('モデルの指定が不正です')
    if device_choice not in ('auto','cuda','cpu'):raise ValueError('実行環境はauto/cuda/cpuを選んでください')
    if len(vocabulary)>400:raise ValueError('固有名詞は400文字以内にしてください')
    if factory is None:
        from faster_whisper import WhisperModel
        factory=WhisperModel
    if gpu_available is None:
        import ctranslate2
        gpu_available=ctranslate2.get_cuda_device_count()>0
    gpu=bool(gpu_available and device_choice!='cpu')
    if device_choice=='cuda' and not gpu:report('GPUが使えないためCPUで実行します。')
    model_name=('large-v3-turbo' if gpu else 'small') if model_choice=='auto' else model_choice
    if not gpu and model_name!='small':report('CPUで大きなモデルを選択しています。全編は非常に時間がかかります。')
    digest=hashlib.sha256()
    with Path(source_path).open('rb') as audio:
        for block in iter(lambda:audio.read(1024*1024),b''):digest.update(block)
    key=dict(audio_sha256=digest.hexdigest(),model=model_name,device=device_choice,gpu=gpu,vocabulary=vocabulary,method='words-v2')
    checkpoint=Path(checkpoint_path)
    if reuse and checkpoint.exists():
        try:
            old=json.loads(checkpoint.read_text())
            if old.get('complete') and old.get('key')==key and old.get('segments'):
                report(f"保存済みの文字起こしを再利用します（{old['engine']['model']} / {old['engine']['device']}）。")
                return old['segments'],dict(old['engine'],reused=True)
        except (ValueError,KeyError,OSError):pass
    plans=[(model_name,'cuda' if gpu else 'cpu')]
    if gpu:
        if model_name not in ('small','large-v3-turbo'):plans.append(('large-v3-turbo','cuda'))
        plans.append(('small','cpu'))
    if gpu:prepare_cuda_libraries()
    vocabulary=' '.join(vocabulary.replace('、',' ').replace(',',' ').split())
    options=dict(language='ja',vad_filter=True,word_timestamps=True,beam_size=5,temperature=0.0,
                 condition_on_previous_text=False,initial_prompt=vocabulary or None,hotwords=vocabulary or None)
    def save(segments,engine,complete):
        data=dict(key=key,segments=segments,engine=engine,complete=complete)
        temp=checkpoint.with_suffix(checkpoint.suffix+'.tmp')
        temp.write_text(json.dumps(data,ensure_ascii=False),encoding='utf-8');temp.replace(checkpoint)
    for model_name,device in plans:
        model=None;stream=None;segments=[]
        engine=dict(model=model_name,device=device,compute_type='float16' if device=='cuda' else 'int8',word_timestamps=True,reused=False)
        report(f'文字起こし：{model_name} / {device}。初回はモデルをダウンロードします。')
        try:
            model=factory(model_name,device=device,compute_type=engine['compute_type'])
            stream,_=model.transcribe(str(source_path),**options)
            for item in stream:
                if not item.text.strip():continue
                segments.append(dict(start=item.start,end=item.end,text=item.text.strip(),speaker=''))
                if len(segments)%25==0:
                    save(segments,engine,False);report(f'文字起こし済み: {item.end/60:.1f}分')
            if not segments:raise ValueError('発話を検出できませんでした')
            save(segments,engine,True)
            report(f'文字起こし完了：{len(segments)}字幕。')
            return segments,engine
        except Exception as error:
            if segments:save(segments,engine,False)
            message=str(error).lower()
            recoverable=any(token in message for token in ('libcublas','cudnn','cuda','out of memory','cublas','gpu'))
            if device!='cuda' or not recoverable:raise
            report('GPUのライブラリ不足またはメモリ不足です。次の構成で最初から再試行します（途中結果は混ぜません）。')
        finally:
            stream=None
            del model
            gc.collect()
    raise RuntimeError('利用できる文字起こし環境がありません')
