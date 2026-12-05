"""Original synthesized sound effects and source-clock placement."""
import math
from pathlib import Path
SFX_DURATIONS={'ping':.8,'pop':.35,'drum':.65}


def effect_samples(kind,rate=22050):
    import numpy as np
    if kind not in SFX_DURATIONS:raise ValueError('効果音の種類が不正です')
    t=np.arange(round(rate*SFX_DURATIONS[kind]))/rate
    if kind=='ping':
        tone=(np.sin(2*np.pi*880*t)+.4*np.sin(2*np.pi*1320*t))*np.exp(-t*6)
    elif kind=='pop':
        tone=np.sin(2*np.pi*(550*t-500*t*t))*np.exp(-t*22)
    else:
        noise=np.random.default_rng(7).normal(0,1,len(t))
        tone=.65*np.sin(2*np.pi*(100*t+2*(1-np.exp(-t*30))))*np.exp(-t*12)+.12*noise*np.exp(-t*25)
    return tone*np.minimum(1,t/.005)*.5


def write_effect_wav(path,samples,rate=22050):
    import numpy as np
    import wave
    with wave.open(str(path),'wb') as output:
        output.setnchannels(1);output.setsampwidth(2);output.setframerate(rate)
        output.writeframes((np.clip(samples,-.95,.95)*32767).astype('<i2').tobytes())
    return Path(path)


def build_sfx_track(events,start,end,path):
    import numpy as np
    if not events:return None
    if not isinstance(events,list) or len(events)>500:raise ValueError('効果音は500件までです')
    rate=22050;audio=np.zeros(round((end-start)*rate),dtype=np.float64);used=False
    for event in events:
        kind=event.get('id');time=float(event.get('time',-1));volume=float(event.get('volume',.6))
        if kind not in SFX_DURATIONS or not math.isfinite(time) or time<0 or not math.isfinite(volume) or not 0<=volume<=1:
            raise ValueError('効果音の時刻・種類・音量を確認してください')
        if time>=end or time+SFX_DURATIONS[kind]<=start:continue
        samples=effect_samples(kind)*volume
        offset=round((time-start)*rate);source=max(0,-offset);target=max(0,offset)
        count=min(len(samples)-source,len(audio)-target)
        if count>0:audio[target:target+count]+=samples[source:source+count];used=True
    return write_effect_wav(path,audio,rate) if used else None
