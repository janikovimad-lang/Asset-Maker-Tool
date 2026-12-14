"""Optional VTK geometry preview of actual CPU-deformed exported vertices (not PBR)."""
import argparse
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from amt.glb import read
from amt.character_assets import accessor
from amt.animation_review import poses,deformed
from amt.animation_tools import tracks,clip


def preview(path,name,out,frames=9):
    import vtk
    from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray,vtk_to_numpy
    d,b=read(path);duration=max(t[-1] for _,_,t,_,_ in tracks(d,b,clip(d,name)));ts=np.linspace(0,duration,frames);parts=[list(deformed(d,b,p)) for p in poses(d,b,name,ts)];xyz=np.concatenate([x for frame in parts for _,_,x in frame]);lo=xyz.min(0);hi=xyz.max(0);center=(lo+hi)/2;scale=max(hi-lo);renderer=vtk.vtkRenderer();renderer.SetBackground(.095,.12,.15);renderer.SetBackground2(.23,.27,.31);renderer.GradientBackgroundOn();camera=renderer.GetActiveCamera();camera.SetPosition(*(center+scale*np.array([1.05,.48,2.4])));camera.SetFocalPoint(*center);camera.SetViewUp(0,1,0);camera.ParallelProjectionOn();camera.SetParallelScale(scale*.62)
    polys=[]
    for _,p,x in parts[0]:
        faces=accessor(d,b,p['indices']).ravel().astype(np.int64).reshape(-1,3) if 'indices' in p else np.arange(len(x),dtype=np.int64).reshape(-1,3);points=vtk.vtkPoints();points.SetData(numpy_to_vtk(x,deep=True));cells=vtk.vtkCellArray();cells.SetData(numpy_to_vtkIdTypeArray(np.arange(0,3*len(faces)+1,3,dtype=np.int64),deep=True),numpy_to_vtkIdTypeArray(faces.ravel(),deep=True));poly=vtk.vtkPolyData();poly.SetPoints(points);poly.SetPolys(cells);mapper=vtk.vtkPolyDataMapper();mapper.SetInputData(poly);actor=vtk.vtkActor();actor.SetMapper(mapper);m=d.get('materials',[])[p['material']] if 'material' in p else {};color=np.array(m.get('pbrMetallicRoughness',{}).get('baseColorFactor',[.5,.5,.5,1]))[:3];actor.GetProperty().SetColor(*np.clip(color**(1/2.2),0,1));actor.GetProperty().SetAmbient(.25);actor.GetProperty().SetDiffuse(.75);renderer.AddActor(actor);polys.append(poly)
    window=vtk.vtkRenderWindow();window.SetOffScreenRendering(1);window.AddRenderer(renderer);window.SetSize(420,420);window.SetMultiSamples(4);images=[]
    for t,frame in zip(ts,parts):
        for poly,(_,_,x) in zip(polys,frame):poly.GetPoints().SetData(numpy_to_vtk(x,deep=True));poly.Modified()
        renderer.ResetCameraClippingRange();window.Render();image=vtk.vtkWindowToImageFilter();image.SetInput(window);image.Update();im=image.GetOutput();arr=vtk_to_numpy(im.GetPointData().GetScalars()).reshape(420,420,-1)[::-1];pic=Image.fromarray(arr.copy()).convert('RGB');draw=ImageDraw.Draw(pic);draw.rectangle((0,390,420,420),fill=(20,28,37));draw.text((12,399),f'{name}  |  {t:.2f} s',fill='white');images.append(pic)
    window.Finalize();out=Path(out);out.parent.mkdir(parents=True,exist_ok=True);images[0].save(out,save_all=True,append_images=images[1:],duration=max(60,int(duration*1000/(frames-1))),loop=0);sheet=Image.new('RGB',(420*min(3,frames),420*((frames+2)//3)),(20,28,37))
    for i,im in enumerate(images):sheet.paste(im,((i%3)*420,(i//3)*420))
    sheet.save(out.with_suffix('.jpg'),quality=90)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('clip');p.add_argument('out');p.add_argument('--frames',type=int,default=9);a=p.parse_args();preview(a.source,a.clip,a.out,a.frames)
