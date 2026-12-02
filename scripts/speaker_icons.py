"""Decode embedded speaker photos locally and fit them inside the icon circle."""
import base64
from io import BytesIO


def paste_speaker_icon(canvas,data,cx,cy,radius):
    from PIL import Image,ImageOps,ImageDraw,ImageChops
    if not isinstance(data,str) or not data.startswith(('data:image/png;base64,','data:image/jpeg;base64,','data:image/webp;base64,')):
        raise ValueError('アイコンはPNG・JPEG・WebP画像を使用してください')
    if len(data)>3*1024*1024:raise ValueError('アイコン画像が大きすぎます。HTMLで選び直してください')
    try:
        raw=base64.b64decode(data.split(',',1)[1],validate=True)
        with Image.open(BytesIO(raw)) as image:
            if image.width*image.height>16_000_000:raise ValueError('アイコン画像の画素数が大きすぎます')
            image=ImageOps.exif_transpose(image).convert('RGBA')
            size=max(1,round(radius*2))
            fitted=ImageOps.fit(image,(size,size),method=Image.Resampling.LANCZOS,centering=(.5,.5))
    except (OSError,ValueError) as error:
        raise ValueError('アイコン画像を読み込めません。HTMLで画像を選び直してください') from error
    mask=Image.new('L',(size,size),0);ImageDraw.Draw(mask).ellipse((0,0,size-1,size-1),fill=255)
    mask=ImageChops.multiply(mask,fitted.getchannel('A'))
    canvas.paste(fitted,(round(cx-radius),round(cy-radius)),mask)
