"""Compose concurrent speakers in one ASS event instead of colliding events."""

def build_caption_events(segments, clip_start, clip_end):
    def stamp(ticks):
        hours,ticks=divmod(ticks,360000)
        minutes,ticks=divmod(ticks,6000)
        seconds,centiseconds=divmod(ticks,100)
        return f'{hours}:{minutes:02}:{seconds:02}.{centiseconds:02}'
    def safe(text):
        return str(text).replace('\\','').replace('{','').replace('}','').replace('\r','').replace('\n',r'\N')
    intervals=[]
    order={}
    for i,s in enumerate(segments):
        start=max(clip_start,float(s['start']));end=min(clip_end,float(s['end']))
        a=max(0,round((start-clip_start)*100));b=round((end-clip_start)*100)
        if b<=a or not str(s.get('text','')).strip():continue
        speaker=str(s.get('speaker','')).strip()
        key=('speaker',speaker) if speaker else ('unknown',i)
        order.setdefault(key,len(order))
        intervals.append((a,b,key,speaker,safe(s['text'])))
    boundaries=sorted({time for row in intervals for time in row[:2]})
    events=[]
    for a,b in zip(boundaries,boundaries[1:]):
        groups={}
        for start,end,key,speaker,text in intervals:
            if start<b and end>a:
                if key not in groups:groups[key]=[speaker,[]]
                if text not in groups[key][1]:groups[key][1].append(text)
        if not groups:continue
        lines=[]
        for key in sorted(groups,key=order.get):
            speaker,texts=groups[key]
            lines.append((safe(speaker)+'：' if speaker else '')+' ／ '.join(texts))
        text=r'\N'.join(lines)
        if events and events[-1][1]==a and events[-1][2]==text:
            events[-1]=(events[-1][0],b,text)
        else:events.append((a,b,text))
    return [f'Dialogue: 0,{stamp(a)},{stamp(b)},Default,,0,0,0,,{text}' for a,b,text in events]
