"""Reproducible synthetic RGBA sequence for testing the external-frame workflow."""
from pathlib import Path
from PIL import Image,ImageDraw
import math

def make(root):
    root=Path(root);root.mkdir(parents=True,exist_ok=True)
    files=[]
    for i in range(12):
        a=2*math.pi*i/12;im=Image.new('RGBA',(192,112),(255,0,255,0));d=ImageDraw.Draw(im);x=96+25*math.cos(a);y=56+18*math.sin(a);d.ellipse((x-19,y-19,x+19,y+19),fill=(255,160,20,255));d.ellipse((x-11,y-11,x+11,y+11),fill=(255,220,130,255));name=f'frame_{i:02}.png';im.save(root/name);files.append(name)
    return files
if __name__=='__main__':
    import sys
    make(sys.argv[1])
