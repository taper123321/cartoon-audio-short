"""python sheet.py <folder> out.jpg [columns]  -> contact sheet with frame numbers"""
import glob, os, sys
from PIL import Image, ImageDraw
f = sorted(glob.glob(os.path.join(sys.argv[1], 'f*.jpg'))); c = int(sys.argv[3]) if len(sys.argv) > 3 else 6; w, h = 300, 533; o = Image.new('RGB', (c * w, -(-len(f) // c) * h)); d = ImageDraw.Draw(o)
for i, p in enumerate(f): x, y = i % c * w, i // c * h; o.paste(Image.open(p).resize((w, h), Image.LANCZOS), (x, y)); d.rectangle((x, y, x + 52, y + 16), fill='#000'); d.text((x + 4, y + 2), os.path.basename(p)[1:5], fill='#fff')
o.save(sys.argv[2], quality=88); print(sys.argv[2], len(f), 'frames')
