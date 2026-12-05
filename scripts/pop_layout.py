from scripts.layout_edit import apply_layout_offsets
"""Reference pink alternating radio composition using the supplied CP_Revenge font."""
import base64
import hashlib
import math
from pathlib import Path
import re
import tempfile
import urllib.request
from scripts.speaker_icons import paste_speaker_icon
from scripts.captions import caption_groups,ass_time,ass_safe
from scripts.radio_layout import fit_text,radio_speakers

CP_FONT_SHA256='864c9e3d78bf15c9068fa489e97d6ce02d661a4304a9ca8712543ae09be34535'
POP_COLORS=dict(background='#FFF6FA',pink='#E54990',light_pink='#E982B1',shadow='#F5C7DD',white='#FFFFFF',ink='#D93681')


def pop_font_path():
    candidates=[Path('web/fonts/CP_Revenge.ttf'),Path('/tmp/campus-fonts/CP_Revenge.ttf')]
    if globals().get('__file__'):
        candidates.insert(0,Path(__file__).resolve().parents[1]/'web/fonts/CP_Revenge.ttf')
    for candidate in candidates:
        if candidate.exists() and hashlib.sha256(candidate.read_bytes()).hexdigest()==CP_FONT_SHA256:return str(candidate)
    # The single-file editor includes the unmodified font, so Colab needs no extra upload.
    target=Path('/tmp/campus-fonts/CP_Revenge.ttf');target.parent.mkdir(exist_ok=True)
    editor=Path('campus-voice-editor.html')
    if editor.exists():
        match=re.search(r'data:font/ttf;base64,([A-Za-z0-9+/=]+)',editor.read_text())
        if match:
            data=base64.b64decode(match[1])
            if hashlib.sha256(data).hexdigest()==CP_FONT_SHA256:
                target.write_bytes(data);return str(target)
    url='https://raw.githubusercontent.com/azqk0stu/cutout-video/main/web/fonts/CP_Revenge.ttf'
    with urllib.request.urlopen(url,timeout=30) as response:data=response.read(4*1024*1024)
    if hashlib.sha256(data).hexdigest()!=CP_FONT_SHA256:raise ValueError('フォントを確認できません。最新版の②を実行してください')
    target.write_bytes(data);return str(target)


def pop_geometry(width,height):
    return dict(title=(.28,.098,.735,.165),portraits=[(.183,.333),(.81,.568)],
                radius=min(width*.108,height*.078),names=[(.052,.389,.315,.418),(.675,.623,.94,.652)],
                boxes=[(.38,.28,.935,.37),(.065,.527,.62,.617)],
                texts=[(.435,.30,.88,.35),(.115,.547,.56,.597)],footer=(.035,.77,.965,.857))


def draw_pop_background(edit,width,height,path,roster):
    from PIL import Image,ImageDraw,ImageFont
    colors=POP_COLORS;geo=apply_layout_offsets(pop_geometry(width,height),edit,width,height,pop=True);font=pop_font_path();scale=min(width,height)
    image=Image.new('RGB',(width,height),'white');draw=ImageDraw.Draw(image)
    left,right=int(width*.045),int(width*.955)
    for y in range(int(height*.022),int(height*.976)):
        t=(y-height*.022)/(height*.954)
        draw.line((left,y,right,y),fill=(255,int(246-2*t),int(250-1*t)))
    tile=max(8,int(width*.020))
    for top in (int(height*.022),int(height*.951)):
        bottom=top+int(height*.025)
        for y in range(top,bottom,tile):
            for x in range(left,right,tile):
                col=(x-left)//tile;row=(y-top)//tile
                fill='#FBD7E7' if col%2==0 and row%2==0 else '#FDE7F0' if col%2!=row%2 else '#FFF4F9'
                draw.rectangle((x,y,min(x+tile-1,right),min(y+tile-1,bottom)),fill=fill)
    def rect(box):return tuple(round(v*(width if i%2==0 else height)) for i,v in enumerate(box))
    def centered(text,box,size,color=colors['pink'],title=False,one_line=False):
        x0,y0,x1,y1=rect(box)
        rows,actual=fit_text(text,(x1-x0-12,y1-y0-6),font,size,max(8,min(int(scale*.014),int((y1-y0-6)/1.3))))
        if one_line:
            for actual in range(size,7,-1):
                f=ImageFont.truetype(font,actual)
                if f.getlength(str(text))<=x1-x0-12 and actual*1.3<=y1-y0-6:
                    rows=[str(text)];break
            else:raise ValueError('番組情報が長すぎます。短くしてください')
        f=ImageFont.truetype(font,actual);lh=actual*1.3;y=(y0+y1-lh*len(rows))/2
        for row in rows:
            point=((x0+x1)/2,y+lh/2)
            if title:
                draw.text((point[0]+scale*.006,point[1]+scale*.008),row,font=f,fill='#C82C79',stroke_width=max(1,int(scale*.004)),stroke_fill='#C82C79',anchor='mm')
                draw.text(point,row,font=f,fill=color,stroke_width=max(2,int(scale*.005)),stroke_fill='white',anchor='mm')
            else:draw.text(point,row,font=f,fill=color,anchor='mm')
            y+=lh
    def star(cx,cy,r,points=5,rotation=-.3):
        coords=[]
        for i in range(points*2):
            angle=rotation+i*math.pi/points;radius=r if i%2==0 else r*.42
            coords.append((cx+math.cos(angle)*radius,cy+math.sin(angle)*radius))
        draw.polygon(coords,fill=colors['pink'])
    tx=geo['title'][0]-.28;ty=geo['title'][1]-.098
    star(width*(.281+tx),height*(.115+ty),scale*.055,rotation=-1.8)
    star(width*(.725+tx),height*(.159+ty),scale*.032,rotation=-1.5)
    for x,y in [(.237,.148),(.716,.091),(.680,.181)]:star(width*(x+tx),height*(y+ty),scale*.018,points=4,rotation=-math.pi/2)
    centered(edit.get('title') or 'タイトル',geo['title'],int(scale*.112),title=True)
    for i,(cx,cy) in enumerate(geo['portraits']):
        r=geo['radius'];x=cx*width;y=cy*height
        draw.ellipse((x-r,y-r,x+r,y+r),fill='white',outline=colors['pink'] if i==0 else colors['light_pink'],width=max(3,int(scale*.016)))
        icon=edit.get('layout',{}).get('speaker_icons',{}).get(roster[i]) if i<len(roster) else None
        if icon:
            paste_speaker_icon(image,icon,x,y,r-max(3,int(scale*.016)))
            draw=ImageDraw.Draw(image)
        # Keep the reference's empty circle when no image is selected.
        box=geo['names'][i]
        draw.rounded_rectangle(rect(box),radius=max(3,int(scale*.009)),fill='white',outline=colors['pink'],width=max(2,int(scale*.004)))
        centered(roster[i] if i<len(roster) else '—',box,int(scale*.035))
    footer=geo['footer'];bounds=rect(footer)
    draw.rounded_rectangle(bounds,radius=int(scale*.025),fill='#FCE7F0',outline=colors['light_pink'],width=max(2,int(scale*.002)))
    def clock(t):
        ticks=round(t*10);return f'{ticks//600}:{(ticks%600)/10:04.1f}'
    layout=edit.get('layout',{})
    values=[layout.get('program_name') or 'ラジオ名',layout.get('episode_date') or '日程',f"{clock(edit['start'])}–{clock(edit['end'])}"]
    for i,value in enumerate(values):
        a=footer[0]+(footer[2]-footer[0])*i/3;b=footer[0]+(footer[2]-footer[0])*(i+1)/3
        if i:draw.line((a*width,bounds[1],a*width,bounds[3]),fill=colors['light_pink'],width=max(1,int(scale*.0015)))
        centered(value,(a+.006,footer[1]+.006,b-.006,footer[3]-.006),int(scale*.035),one_line=True)
    image.save(path)


def pop_caption_events(edit,width,height,roster):
    geo=apply_layout_offsets(pop_geometry(width,height),edit,width,height,pop=True);font=pop_font_path();events=[];scale=min(width,height)
    def event(a,b,layer,tags,body):events.append(f'Dialogue: {layer},{ass_time(a)},{ass_time(b)},Default,,0,0,0,,{{{tags}}}{body}')
    def color(value):return '&H'+value[5:7]+value[3:5]+value[1:3]+'&'
    for a,b,groups in caption_groups([s for s in edit['segments'] if not s.get('event')],edit['start'],edit['end']):
        for speaker,text in groups:
            i=roster.index(speaker or '話者');x0,y0,x1,y1=geo['boxes'][i]
            x=x0*width;y=y0*height;w=(x1-x0)*width;h=(y1-y0)*height;slant=width*.045;tail=height*.020
            if i==0:
                k=w*.14
                shape=f'm {slant:.1f} 0 l {w:.1f} 0 l {w-slant:.1f} {h:.1f} l {k+slant*.5:.1f} {h:.1f} l {k:.1f} {h+tail:.1f} l {k:.1f} {h:.1f} l 0 {h:.1f} l {slant:.1f} 0'
            else:
                k=w*.80
                shape=f'm 0 0 l {w-slant:.1f} 0 l {w:.1f} {h:.1f} l {k+slant*.5:.1f} {h:.1f} l {k+slant*.5:.1f} {h+tail:.1f} l {k:.1f} {h:.1f} l {slant:.1f} {h:.1f} l 0 0'
            border=POP_COLORS['pink'] if i==0 else POP_COLORS['light_pink']
            base=f'\\an7\\p1\\bord{scale*.007:.1f}\\shad0'
            event(a,b,10+i*3,base+f'\\pos({x+scale*.005:.1f},{y+scale*.009:.1f})\\1c{color(POP_COLORS["shadow"])}\\3c{color(POP_COLORS["shadow"])}',shape)
            event(a,b,11+i*3,base+f'\\pos({x:.1f},{y:.1f})\\1c&HFFFFFF&\\3c{color(border)}',shape)
            tx0,ty0,tx1,ty1=geo['texts'][i]
            rows,size=fit_text(text,((tx1-tx0)*width,(ty1-ty0)*height),font,int(scale*.04),max(12,int(scale*.018)))
            body=r'\N'.join(ass_safe(row) for row in rows)
            tags=f'\\fnCP_Revenge\\an5\\pos({(tx0+tx1)*width/2:.1f},{(ty0+ty1)*height/2:.1f})\\fs{size}\\bord0\\shad0\\1c{color(POP_COLORS["pink"])}'
            event(a,b,12+i*3,tags,body)
    return events
