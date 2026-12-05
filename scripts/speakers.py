"""Colab speaker clustering using a public WavLM speaker embedding model.

Labels are estimates per transcript segment, not overlapping-source separation.
"""

def labels_to_segments(segments, labels):
    if len(segments) != len(labels):
        raise ValueError('話者ラベルと字幕の件数が一致しません')
    names = {}
    result = []
    for segment, label in zip(segments, labels):
        if label not in names:
            names[label] = f'話者{len(names)+1}'
        result.append(dict(segment, speaker=names[label]))
    return result


def annotate_speaker_review(segments, labels, embeddings=None):
    """Heuristic review cues, never calibrated confidence or correctness rates."""
    result=labels_to_segments(segments,labels)
    if embeddings is None:
        for segment in result:
            segment['speaker_review']={'needs_review':True,'reasons':['人数指定のみで音声の判別を行っていません'],'method':'not-scored'}
            segment['speaker_confirmed']=False
        return result
    import numpy as np
    vectors=np.asarray(embeddings,dtype=float)
    if vectors.ndim!=2 or not np.isfinite(vectors).all():raise ValueError('話者特徴量が不正です')
    if len(vectors)!=len(segments):raise ValueError('話者特徴量と字幕の件数が一致しません')
    norms=np.linalg.norm(vectors,axis=1,keepdims=True)
    vectors=vectors/np.maximum(norms,1e-12)
    labels=np.asarray(labels);unique=list(dict.fromkeys(labels.tolist()))
    centers={label:vectors[labels==label].mean(axis=0) for label in unique}
    def similarity(vector,center):
        norm=float(np.linalg.norm(center))
        return float(np.dot(vector,center)/norm) if norm>1e-12 else 0.
    for i,segment in enumerate(result):
        reasons=[];label=labels[i];members=np.flatnonzero(labels==label)
        peers=members[members!=i]
        own=similarity(vectors[i],vectors[peers].mean(axis=0)) if len(peers) else 0.
        others=[similarity(vectors[i],centers[other]) for other in unique if other!=label]
        margin=own-max(others) if others else None
        if segment['end']-segment['start']<1.2:reasons.append('発話が短く、声の特徴が不足')
        if segment['end']-segment['start']>8:reasons.append('長い字幕内で話者が交代している可能性')
        if len(peers)==0:reasons.append('同じ話者とされた他の発話がなく比較できません')
        elif own<.65:reasons.append('同じ話者の他の発話と声の特徴が離れています')
        if not others:reasons.append('比較する別話者がいないため判別の確認が必要')
        elif margin<.12:reasons.append('別の話者の声の特徴に近く、判別が曖昧')
        segment['speaker_review']={'needs_review':bool(reasons),'reasons':reasons,'method':'leave-one-out-cosine-v1','similarity':round(own,4),'margin':round(margin,4) if margin is not None else None}
        segment['speaker_confirmed']=False
    return result


def cluster_speakers(embeddings, num_speakers=0):
    """0 means unknown: estimate clusters with a cosine-distance threshold.

    Threshold .35 is a heuristic, not a calibrated speaker-count guarantee.
    """
    from sklearn.cluster import AgglomerativeClustering
    if len(embeddings) == 1:
        return [0]
    options = dict(metric='cosine', linkage='average')
    if num_speakers:
        options['n_clusters'] = num_speakers
    else:
        options.update(n_clusters=None, distance_threshold=.35)
    labels = AgglomerativeClustering(**options).fit_predict(embeddings)
    if not num_speakers and len(set(labels)) > 10:
        labels = AgglomerativeClustering(n_clusters=10, **dict(metric='cosine', linkage='average')).fit_predict(embeddings)
    return labels.tolist()


def diarize_segments(audio_path, segments, num_speakers=0):
    """Cluster per-segment embeddings. 0 estimates an unknown speaker count.

    Uses at most 6 seconds of each utterance to bound model memory use. Short
    utterances and speaker changes within one subtitle are inherently uncertain.
    """
    import subprocess
    import tempfile
    from pathlib import Path
    import numpy as np
    import torch
    from transformers import AutoFeatureExtractor, AutoModelForAudioXVector
    if not isinstance(num_speakers, int) or not 0 <= num_speakers <= 10:
        raise ValueError('話者数は0（不明）または1〜10の整数にしてください')
    if not segments:
        raise ValueError('話者解析する字幕がありません')
    if len(segments) < num_speakers:
        raise ValueError('字幕数より話者数が多いため、話者数を減らしてください')
    if num_speakers == 1:
        return annotate_speaker_review(segments, [0]*len(segments))
    model_id = 'microsoft/wavlm-base-plus-sv'
    extractor = AutoFeatureExtractor.from_pretrained(model_id)
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    speaker_model = AutoModelForAudioXVector.from_pretrained(model_id).to(device).eval()
    embeddings = []
    # Disk-backed PCM avoids loading an entire 50-minute waveform into RAM.
    with tempfile.TemporaryDirectory() as directory:
        pcm = Path(directory)/'voice.f32'
        subprocess.run(['ffmpeg','-y','-v','error','-i',str(audio_path),'-vn','-ar','16000','-ac','1','-f','f32le',str(pcm)],check=True)
        audio = np.memmap(pcm, dtype='float32', mode='r')
        try:
            for i, segment in enumerate(segments):
                start = int(segment['start']*16000)
                end = min(len(audio), int(segment['end']*16000), start+6*16000)
                if end <= start:
                    raise ValueError('字幕時刻が元音声の範囲を超えています')
                clip = np.array(audio[start:end])
                if len(clip) < 16000:
                    clip = np.pad(clip, (0,16000-len(clip)))
                inputs = extractor(clip, sampling_rate=16000, return_tensors='pt', padding=True)
                with torch.inference_mode():
                    vector = speaker_model(**{k:v.to(device) for k,v in inputs.items()}).embeddings
                    vector = torch.nn.functional.normalize(vector, dim=-1)
                embeddings.append(vector[0].cpu().numpy())
                if (i+1)%25 == 0:
                    print(f'話者解析: {i+1}/{len(segments)}字幕')
        finally:
            del audio
    labels = cluster_speakers(np.stack(embeddings), num_speakers)
    print(f'話者数: {len(set(labels))}人（' + ('自動推定' if num_speakers == 0 else '人数指定') + '）。試聴して確認してください。')
    del speaker_model
    if device == 'cuda':
        torch.cuda.empty_cache()
    return annotate_speaker_review(segments, labels, embeddings)
