"""cover.py frame.jpg out.jpg TITLE SUBTITLE : cover picture (take the frame with NOCAP=1). FONT overrides the font file."""
import sys,os
from PIL import Image,ImageDraw,ImageFont,ImageFilter
s,o,a,b=sys.argv[1:5];im=Image.open(s).convert('RGB');W,H=im.size;D=310;n=Image.new('RGB',(W,H),(4,7,18));n.paste(im.transpose(Image.FLIP_TOP_BOTTOM).crop((0,H-D,W,H)),(0,0));n.paste(im.crop((0,0,W,H-D)),(0,D));im=n;g=Image.new('L',(1,H));[g.putpixel((0,y),int(235*max(0,1-y/640)**1.1)) for y in range(H)];im.paste((2,4,14),(0,0),g.resize((W,H)))
FT=next((f for f in(os.environ.get('FONT',''),'C:/Windows/Fonts/seguibl.ttf','C:/Windows/Fonts/ariblk.ttf','/System/Library/Fonts/Supplemental/Arial Black.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf') if f and os.path.exists(f)),None);assert FT,'set FONT to a bold .ttf file';F=lambda z:ImageFont.truetype(FT,z);d=ImageDraw.Draw(im);z=260
while d.textlength(a,F(z))>W-110:z-=4
d.text((W/2,250),a,font=F(z),fill='#ffd061',anchor='mm',stroke_width=12,stroke_fill='#05070f');z=92
while d.textlength(b,F(z))>W-130:z-=2
d.text((W/2,250+170),b,font=F(z),fill='#ffffff',anchor='mm',stroke_width=9,stroke_fill='#05070f');im.save(o,quality=93)
