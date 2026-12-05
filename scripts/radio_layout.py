from scripts.layout_edit import apply_layout_offsets
"""Purple radio card matching the user's reference; no external design assets."""
from pathlib import Path
import subprocess
from scripts.speaker_icons import paste_speaker_icon
from scripts.captions import caption_groups, ass_time, ass_safe

RADIO_COLORS=dict(base='#872D7F',background='#F4E9F7',text='#FFF8FD',ink='#64245E',frame='#B88BB9',muted='#85617E',
                  accent_a='#B75BA4',fill_a='#872D7F',accent_b='#AD90D0',fill_b='#6D4C8D')


def radio_geometry(width,height):
    # Portrait reference; square/wide retain the same hierarchy in two columns.
    if height/width>1.4:
        return dict(title=(.05,.045,.95,.145),portraits=[(.29,.28),(.71,.28)],radius=.125,
                    names=[(.12,.365,.47,.415),(.53,.365,.88,.415)],
                    boxes=[(.05,.505,.95,.625),(.05,.70,.95,.82)],
                    texts=[(.095,.525,.905,.605),(.095,.72,.905,.80)],footer=(.04,.90,.96,.96))
    return dict(title=(.04,.035,.96,.16),portraits=[(.27,.32),(.73,.32)],radius=.075 if width>height else .10,
                names=[(.10,.435,.44,.51),(.56,.435,.90,.51)],
                boxes=[(.04,.61,.49,.78),(.51,.61,.96,.78)],
                texts=[(.075,.635,.455,.755),(.545,.635,.925,.755)],footer=(.04,.90,.96,.975))


def font_path():
    path=subprocess.run(['fc-match','Noto Sans CJK JP:style=Bold','-f','%{file}'],capture_output=True,text=True,check=True).stdout.strip()
    if not path:raise ValueError('日本語フォントがありません。Colabの①を実行してください')
    return path


def fit_text(text,box,path,maximum,minimum=16):
    from PIL import ImageFont
    width,height=box
    text=str(text).replace('\r','')
    for size in range(maximum,minimum-1,-1):
        font=ImageFont.truetype(path,size)
        rows=[]
        for paragraph in text.split('\n'):
            row=''
            for char in paragraph:
                if row and font.getlength(row+char)>width:
                    rows.append(row);row=char
                else:row+=char
            rows.append(row)
        if len(rows)*size*1.3<=height:return rows,size
    raise ValueError('文字が枠に収まりません。タイトル・話者名・字幕を短くしてください')


def radio_speakers(edit):
    names=list(dict.fromkeys(str(s.get('speaker','')).strip() or '話者' for s in edit['segments'] if not s.get('event')))
    preferred=edit.get('layout',{}).get('speaker_order',[])
    ordered=[str(name) for name in preferred if name]
    ordered=list(dict.fromkeys(ordered+names))
    if len(ordered)>2:raise ValueError('このレイアウトは2人用です。話者名を2人に整理するか「シンプル」を選択してください')
    return ordered


def draw_radio_background(edit,width,height,path,roster):
    from PIL import Image,ImageDraw,ImageFont
    colors=RADIO_COLORS;geo=apply_layout_offsets(radio_geometry(width,height),edit,width,height,pop=False);font=font_path()
    image=Image.new('RGB',(width,height),colors['background']);draw=ImageDraw.Draw(image)
    # A subtle same-hue vertical gradient.
    for y in range(height):
        t=y/max(1,height-1);draw.line([(0,y),(width,y)],fill=(int(249-10*t),int(241-17*t),int(251-8*t)))
    scale=min(width,height)
    def rect(box):return tuple(round(v*(width if i%2==0 else height)) for i,v in enumerate(box))
    def centered(text,box,size,color=colors['ink']):
        x0,y0,x1,y1=rect(box);rows,actual=fit_text(text,(x1-x0-24,y1-y0-12),font,size,max(8,min(int(scale*.018),int((y1-y0-12)/1.3))))
        f=ImageFont.truetype(font,actual);line_height=actual*1.3
        y=(y0+y1-line_height*len(rows))/2
        for row in rows:
            draw.text(((x0+x1)/2,y+line_height/2),row,font=f,fill=color,anchor='mm');y+=line_height
    title=geo['title'];draw.rounded_rectangle(rect(title),radius=int(scale*.025),outline=colors['frame'],width=max(2,int(scale*.004)))
    centered(edit.get('title') or 'ラジオ切り抜き',(title[0]+.015,title[1]+.005,title[2]-.015,title[3]-.005),int(scale*.085))
    for i,(cx,cy) in enumerate(geo['portraits']):
        accent=colors['accent_a' if i==0 else 'accent_b'];r=width*geo['radius'];x=cx*width;y=cy*height
        avatar=Image.new('RGBA',(round(r*2),round(r*2)),(0,0,0,0));d=ImageDraw.Draw(avatar)
        d.ellipse((0,0,2*r-1,2*r-1),fill='#FFF9FD')
        d.ellipse((r*.64,r*.38,r*1.36,r*1.10),fill=colors['ink'])
        d.ellipse((r*.27,r*1.02,r*1.73,r*2.5),fill=colors['ink'])
        mask=Image.new('L',avatar.size,0);ImageDraw.Draw(mask).ellipse((0,0,avatar.width-1,avatar.height-1),fill=255)
        image.paste(avatar,(round(x-r),round(y-r)),mask)
        icon=edit.get('layout',{}).get('speaker_icons',{}).get(roster[i]) if i<len(roster) else None
        if icon:
            draw=ImageDraw.Draw(image);draw.ellipse((x-r,y-r,x+r,y+r),fill='white')
            paste_speaker_icon(image,icon,x,y,r-max(3,int(scale*.007)))
        draw=ImageDraw.Draw(image)
        draw.ellipse((x-r,y-r,x+r,y+r),outline=accent,width=max(3,int(scale*.007)))
        box=geo['names'][i];draw.rounded_rectangle(rect(box),radius=int(scale*.014),outline=accent,width=max(2,int(scale*.004)))
        centered(roster[i] if i<len(roster) else '—',box,int(scale*.047))
    footer=geo['footer'];box=rect(footer);draw.rounded_rectangle(box,radius=int(scale*.02),outline=colors['frame'],width=max(2,int(scale*.003)))
    def clock(value):return f'{int(value//60)}:{value%60:04.1f}'
    layout=edit.get('layout',{})
    values=[layout.get('program_name') or 'Campus Voice',layout.get('episode_date') or '—',f"{clock(edit['start'])}–{clock(edit['end'])}"]
    for i,(label,value) in enumerate(zip(['番組名','日程','切り抜き時間'],values)):
        a=footer[0]+(footer[2]-footer[0])*i/3;b=footer[0]+(footer[2]-footer[0])*(i+1)/3
        if i:draw.line((a*width,box[1],a*width,box[3]),fill=colors['frame'],width=max(2,int(scale*.002)))
        centered(label,(a,footer[1]+.002,b,footer[1]+(footer[3]-footer[1])*.38),int(scale*.021),colors['muted'])
        centered(value,(a,footer[1]+(footer[3]-footer[1])*.35,b,footer[3]-.002),int(scale*.030))
    image.save(path)


def radio_caption_events(edit,width,height,roster):
    geo=apply_layout_offsets(radio_geometry(width,height),edit,width,height,pop=False);font=font_path();colors=RADIO_COLORS;events=[]
    def color(hex_value):return '&H'+hex_value[5:7]+hex_value[3:5]+hex_value[1:3]+'&'
    def event(a,b,layer,tags,body):
        events.append(f'Dialogue: {layer},{ass_time(a)},{ass_time(b)},Default,,0,0,0,,{{{tags}}}{body}')
    for a,b,groups in caption_groups([s for s in edit['segments'] if not s.get('event')],edit['start'],edit['end']):
        for name,text in groups:
            name=name or '話者';i=roster.index(name);accent=colors['accent_a' if i==0 else 'accent_b'];fill=colors['fill_a' if i==0 else 'fill_b']
            x0,y0,x1,y1=geo['boxes'][i];x=x0*width;y=y0*height;w=(x1-x0)*width;h=(y1-y0)*height;r=min(width,height)*.045
            # ASS cubic path for a rounded speech card.
            shape=f'm {r:.1f} 0 l {w-r:.1f} 0 b {w:.1f} 0 {w:.1f} 0 {w:.1f} {r:.1f} l {w:.1f} {h-r:.1f} b {w:.1f} {h:.1f} {w:.1f} {h:.1f} {w-r:.1f} {h:.1f} l {r:.1f} {h:.1f} b 0 {h:.1f} 0 {h:.1f} 0 {h-r:.1f} l 0 {r:.1f} b 0 0 0 0 {r:.1f} 0'
            style=f'\\an7\\p1\\bord{max(3,width*.006):.1f}\\shad0\\1c{color(fill)}\\3c{color(accent)}'
            tailw=width*.06;tailh=height*.025
            if i==0:tx=x+width*.055;ty=y-tailh;tail=f'm 0 0 l {tailw:.1f} {tailh:.1f} l {tailw*.25:.1f} {tailh:.1f} l 0 0'
            else:tx=x+w-width*.12;ty=y+h-tailh*.2;tail=f'm 0 0 l {tailw:.1f} {tailh:.1f} l {tailw*.72:.1f} 0 l 0 0'
            event(a,b,10+i*3,style+f'\\pos({tx:.1f},{ty:.1f})',tail)
            event(a,b,11+i*3,style+f'\\pos({x:.1f},{y:.1f})',shape)
            tx0,ty0,tx1,ty1=geo['texts'][i]
            rows,size=fit_text(text,((tx1-tx0)*width,(ty1-ty0)*height),font,int(min(width,height)*.05),max(16,int(min(width,height)*.021)))
            content=r'\N'.join(ass_safe(row) for row in rows)
            tags=f'\\an5\\pos({(tx0+tx1)*width/2:.1f},{(ty0+ty1)*height/2:.1f})\\fs{size}\\bord0\\shad0\\1c{color(colors["text"])}'
            event(a,b,12+i*3,tags,content)
    return events
