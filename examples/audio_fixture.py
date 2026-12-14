"""Reproducible synthetic fixture, not a field recording."""
from pathlib import Path
import numpy as np
from scipy.io import wavfile

def make(root):
    root=Path(root);root.mkdir(parents=True,exist_ok=True);r=44100;t=np.arange(r*3)/r; rng=np.random.default_rng(413);a=(.35*np.sin(2*np.pi*117*t)+.12*np.sin(2*np.pi*371*t))*np.exp(-t*2.7)+.035*rng.normal(size=len(t))*np.exp(-t*5);a*=np.minimum(t/.006,1);p=root/'fixture.wav';wavfile.write(p,r,np.int16(a*32767));return p
if __name__=='__main__':make(Path(__file__).parent)
