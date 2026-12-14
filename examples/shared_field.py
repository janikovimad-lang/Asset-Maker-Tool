"""One shared scalar field drives geometry, material and existing VFX operations."""
from pathlib import Path
import sys
import numpy as np
from amt.data_core import Field, displace_vertices, export_field
from amt.common import Context
from amt.universal_material import compose
from amt.volume_fields import GasGrid
from amt.volume_render import render_volume

root=Path(sys.argv[1] if len(sys.argv)>1 else 'output/shared_field')
root.mkdir(parents=True,exist_ok=False)
z,y,x=np.mgrid[-1:1:24j,-1:1:24j,-1:1:24j]
field=Field(np.exp(-4*(x*x+y*y+z*z)),(-1.,)*3,(2/23,)*3,('z','y','x'))
export_field(root/'field',field)
positions=np.array([[0.,0.,0.],[.5,0.,0.],[.9,0.,0.]])
np.save(root/'vertices.npy',displace_vertices(positions,np.broadcast_to([0,1,0],positions.shape),field,points_axes=('x','y','z'),scale=.12))
material=root/'material';material.mkdir()
p={'size':128,'tile_m':2.,'fields':{'damage':{'kind':'shared','name':'damage','axes':['y','x','z'],'origin':[-1.,-1.,0.],'span':[2.,2.],'range':[0.,1.]}},'base':{'surface':{'color':[.22,.25,.28],'roughness':.65,'height_mm':{'field':'damage','range':[0,-12]}}},'layers':[{'mask':'damage','surface':{'color':[.64,.18,.05],'roughness':.85}}]}
compose(Context(root,material,{}),p,shared_fields={'damage':field})
g=GasGrid(32,42,'smoke');force=field.with_values(np.stack([z*0,-field.values,z*0],-1),'art velocity')
for i in range(12):g.step(.03,0,force=force,density_source=field)
beauty,emission=render_volume(g.density,g.heat,'smoke',128);beauty.save(root/'effect.png')
print(root)
