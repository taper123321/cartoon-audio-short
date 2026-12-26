"""sheet.py folder out.jpg [columns] [width] : contact sheet"""
import sys,glob
from PIL import Image,ImageDraw
d,o=sys.argv[1:3];C=int(sys.argv[3]) if len(sys.argv)>3 else 5;w=int(sys.argv[4]) if len(sys.argv)>4 else 480;F=sorted(glob.glob(d+'/*.jpg'));h=w*16//9;R=-(-len(F)//C);S=Image.new('RGB',(C*(w+4),R*(h+4)),'#777')
for i,f in enumerate(F):
    im=Image.open(f).resize((w,h));ImageDraw.Draw(im).text((6,4),str(i+1),fill='#0ff');S.paste(im,((i%C)*(w+4),(i//C)*(h+4)))
S.save(o,quality=86);print(S.size)
