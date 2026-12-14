"""Create an original smooth-skin test mesh, not a human anatomical asset."""
from pathlib import Path
import sys
import numpy as np
from amt.glb import Writer
from amt.nature import curved_tube

def create(path):
    y=np.linspace(0,1.4,29);mesh=curved_tube(np.c_[y*0,y,y*0],np.full(len(y),.09),12);w=Writer();w.add('flexible_hose',mesh,{'name':'hose','color':[.23,.42,.55,1],'roughness':.55});w.write(Path(path))
if __name__=='__main__':create(sys.argv[1])
