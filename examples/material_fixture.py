"""Create a deterministic synthetic photo-intake fixture, not a photograph."""
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter
from PIL import Image


def make(root):
    root=Path(root);root.mkdir(parents=True,exist_ok=True)
    n=384;rng=np.random.default_rng(42);y,x=np.mgrid[0:n,0:n]/n
    noise=gaussian_filter(rng.normal(size=(n,n)),2);noise/=noise.std()
    color=np.array([.54,.48,.39])*(.65+.55*x+.15*y+.035*noise)[:,:,None]
    Image.fromarray(np.uint8(np.clip(color,0,1)*255)).save(root/'synthetic_source.png')
    h=np.clip(.5+.12*noise+.08*x,0,1);Image.fromarray(np.uint16(h*65535)).save(root/'synthetic_height.png')

if __name__=='__main__':make(Path(__file__).parent)
