"""Translate preset groups using source-independent frame-relative offsets."""
import copy
import math
LAYOUT_GROUPS=('title','speakerA','speakerB','subtitleA','subtitleB','footer')


def apply_layout_offsets(geometry,edit,width,height,pop=False):
    geo=copy.deepcopy(geometry)
    offsets=edit.get('layout',{}).get('offsets',{})
    if not isinstance(offsets,dict) or any(key not in LAYOUT_GROUPS for key in offsets):raise ValueError('配置の設定が不正です')
    for key,offset in offsets.items():
        if not isinstance(offset,dict) or set(offset)-{'x','y'}:raise ValueError('配置の設定が不正です')
        x,y=offset.get('x',0),offset.get('y',0)
        if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or abs(v)>.2 for v in (x,y)):
            raise ValueError('配置の移動量は画面の±20%以内にしてください')
        if key in ('title','footer'):
            boxes=[geo[key]]
            if key=='title' and pop:boxes.append((.22,.07,.77,.20))
        elif key.startswith('speaker'):
            i=0 if key.endswith('A') else 1
            cx,cy=geo['portraits'][i];radius=geo['radius'] if pop else geo['radius']*width
            boxes=[geo['names'][i],(cx-radius/width,cy-radius/height,cx+radius/width,cy+radius/height)]
        else:
            i=0 if key.endswith('A') else 1
            box=geo['boxes'][i]
            boxes=[(box[0]-.015,box[1]-.015,box[2]+.015,box[3]+.04)]
        # Keep each group inside the frame, independently for every output aspect.
        x=max(-min(b[0] for b in boxes),min(x,1-max(b[2] for b in boxes)))
        y=max(-min(b[1] for b in boxes),min(y,1-max(b[3] for b in boxes)))
        def move(box):return tuple(value+(x if j%2==0 else y) for j,value in enumerate(box))
        if key in ('title','footer'):geo[key]=move(geo[key])
        elif key.startswith('speaker'):
            geo['portraits'][i]=(geo['portraits'][i][0]+x,geo['portraits'][i][1]+y)
            geo['names'][i]=move(geo['names'][i])
        else:
            geo['boxes'][i]=move(geo['boxes'][i]);geo['texts'][i]=move(geo['texts'][i])
    return geo
