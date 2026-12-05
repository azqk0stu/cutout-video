"""Shared FFmpeg renderer for the button-based Colab interface."""
from scripts.captions import build_caption_events
from scripts.radio_layout import draw_radio_background, radio_caption_events, radio_speakers
from scripts.pop_layout import draw_pop_background, pop_caption_events, pop_font_path
from scripts.bgm import resolve_bgm
from scripts.sfx import build_sfx_track
import shutil
import math
import subprocess
import tempfile
from pathlib import Path


def render_clip(audio_path, edit, bgm=None):
    audio_path = Path(audio_path).resolve()
    bgm = str(Path(bgm).resolve()) if bgm else None
    work = Path(tempfile.mkdtemp(prefix='campus-clip-'))
    bgm = resolve_bgm(edit,bgm,work)
    start,end=float(edit['start']),float(edit['end']); duration=end-start
    assert math.isfinite(duration) and 0<duration<=600
    size={'vertical':(1080,1920),'square':(1080,1080),'landscape':(1920,1080)}[edit['format']]
    def stamp(t):
        cs=max(0,round(t*100)); h,cs=divmod(cs,360000); m,cs=divmod(cs,6000); s,cs=divmod(cs,100)
        return f'{h}:{m:02}:{s:02}.{cs:02}'
    def safe_text(t):
        return str(t).replace('\\','').replace('{','').replace('}','').replace('\n',r'\N').replace('\r','')
    w,h=size
    header=f"""[Script Info]
    ScriptType: v4.00+
    PlayResX: {w}
    PlayResY: {h}
    WrapStyle: 0
    [V4+ Styles]
    Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
    Style: Default,Noto Sans CJK JP,56,&H00FFFFFF,&H00FFFFFF,&H00203930,&H00203930,0,0,0,0,100,100,0,0,1,3,0,5,80,80,60,1
    [Events]
    Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
    """
    preset=edit.get('layout',{}).get('preset','simple')
    if preset not in ('simple','radio-purple','radio-pop'):raise ValueError('レイアウトの指定が不正です')
    if preset=='radio-pop':
        roster=radio_speakers(edit)
        shutil.copy2(pop_font_path(),work/'CP_Revenge.ttf')
        draw_pop_background(edit,w,h,work/'background.png',roster)
        lines=pop_caption_events(edit,w,h,roster)
    elif preset=='radio-purple':
        roster=radio_speakers(edit)
        draw_radio_background(edit,w,h,work/'background.png',roster)
        lines=radio_caption_events(edit,w,h,roster)
    else:
        lines=build_caption_events(edit['segments'],start,end)
    if preset in ('radio-purple','radio-pop'):
        sound_events=[s for s in edit['segments'] if s.get('event')]
        for line in build_caption_events(sound_events,start,end):
            position=r'{\an5\pos('+str(w//2)+','+str(round(h*(.70 if preset=='radio-pop' else .86)))+r')\fs38}'
            fields=line.split(',',9)
            fields[9]=position+fields[9]
            lines.append(','.join(fields))
    (work / 'captions.ass').write_text(header+'\n'.join(lines),encoding='utf-8')
    cmd=['ffmpeg','-y','-f','lavfi','-i',f'color=c=0x173e35:s={w}x{h}:r=30:d={duration}', '-ss',str(start),'-t',str(duration),'-i',str(audio_path)]
    if preset in ('radio-purple','radio-pop'):
        cmd=['ffmpeg','-y','-loop','1','-framerate','30','-i','background.png','-ss',str(start),'-t',str(duration),'-i',str(audio_path)]
    filters=[];mix=['[1:a]'];next_input=2
    if bgm:
        volume=float(edit.get('bgm_volume',0.12)); assert 0<=volume<=1
        cmd+=['-stream_loop','-1','-i',bgm]
        filters.append(f'[{next_input}:a]volume={volume},afade=t=in:d=1,afade=t=out:st={max(0,duration-1)}:d=1[bg]')
        mix.append('[bg]');next_input+=1
    effects=build_sfx_track(edit.get('sfx',[]),start,end,work/'effects.wav')
    if effects:
        cmd+=['-i',str(effects)];mix.append(f'[{next_input}:a]')
    if len(mix)>1:
        filters.append(''.join(mix)+f'amix=inputs={len(mix)}:duration=first:normalize=0[a]')
        cmd+=['-filter_complex',';'.join(filters),'-map','0:v','-map','[a]']
    else:cmd+=['-map','0:v','-map','1:a']
    cmd+=['-vf','ass=captions.ass:fontsdir=.','-t',str(duration),'-c:v','libx264','-preset','fast','-threads','2','-pix_fmt','yuv420p','-c:a','aac','-movflags','+faststart','clip.mp4']
    subprocess.run(cmd,check=True,cwd=work,capture_output=True)
    return work / 'clip.mp4'
