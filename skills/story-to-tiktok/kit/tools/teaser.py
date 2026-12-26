"""teaser.py frame.jpg web/card_<part>.jpg : blurred picture of the next part for the end card (take the frame with NOCAP=1)"""
import sys
from PIL import Image,ImageFilter
Image.open(sys.argv[1]).crop((90,300,990,1520)).resize((675,915)).filter(ImageFilter.GaussianBlur(10)).point(lambda v:min(255,int(v*1.4))).save(sys.argv[2],quality=92)
