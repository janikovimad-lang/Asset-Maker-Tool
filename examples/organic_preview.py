"""Optional QA script: render static GLB geometry using external Trimesh + VTK.
Material factors by default; optional base-color textures. Not glTF PBR, skin or morph deformation.
Run from AMT root: python examples/organic_preview.py INPUT.glb OUTPUT.png
"""
import sys
from pathlib import Path
import numpy as np
import trimesh
import vtk
from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray


def preview(source,target,basecolor=False):
    scene=trimesh.load(source,force='scene',process=False); lo,hi=scene.bounds; center=(lo+hi)/2; scale=max(hi-lo); renderer=vtk.vtkRenderer();renderer.SetBackground(.095,.12,.15);renderer.SetBackground2(.24,.28,.31);renderer.GradientBackgroundOn()
    for node in scene.graph.nodes_geometry:
        transform,name=scene.graph[node];mesh=scene.geometry[name];xyz=trimesh.transform_points(mesh.vertices,transform);faces=np.asarray(mesh.faces,dtype=np.int64);points=vtk.vtkPoints();points.SetData(numpy_to_vtk(xyz,deep=True));cells=vtk.vtkCellArray();cells.SetData(numpy_to_vtkIdTypeArray(np.arange(0,3*len(faces)+1,3,dtype=np.int64),deep=True),numpy_to_vtkIdTypeArray(faces.ravel(),deep=True));poly=vtk.vtkPolyData();poly.SetPoints(points);poly.SetPolys(cells)
        n=mesh.vertex_normals@np.linalg.inv(transform[:3,:3]);n/=np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-12);poly.GetPointData().SetNormals(numpy_to_vtk(n,deep=True));mapper=vtk.vtkPolyDataMapper();mapper.SetInputData(poly);actor=vtk.vtkActor();actor.SetMapper(mapper);m=getattr(mesh.visual,'material',None);color=np.asarray(getattr(m,'baseColorFactor',[140,140,140,255]),float)[:3]/255;actor.GetProperty().SetColor(*np.clip(color,0,1));actor.GetProperty().SetAmbient(.25);actor.GetProperty().SetDiffuse(.75);actor.GetProperty().SetSpecular(.12);actor.GetProperty().SetSpecularPower(25);renderer.AddActor(actor)
        if basecolor and m is not None and getattr(m,'baseColorTexture',None) is not None and getattr(mesh.visual,'uv',None) is not None:
            pixels=np.ascontiguousarray(np.asarray(m.baseColorTexture.convert('RGB'))[::-1]);h,w=pixels.shape[:2];image=vtk.vtkImageData();image.SetDimensions(w,h,1);image.GetPointData().SetScalars(numpy_to_vtk(pixels.reshape(-1,3),deep=True));texture=vtk.vtkTexture();texture.SetInputData(image);texture.InterpolateOn();texture.RepeatOn();poly.GetPointData().SetTCoords(numpy_to_vtk(np.asarray(mesh.visual.uv,dtype=np.float32),deep=True));actor.SetTexture(texture)
    floor=vtk.vtkPlaneSource(); y=lo[1]-.015*scale;floor.SetOrigin(center[0]-scale*3,y,center[2]-scale*3);floor.SetPoint1(center[0]-scale*3,y,center[2]+scale*3);floor.SetPoint2(center[0]+scale*3,y,center[2]-scale*3);floor.Update();fm=vtk.vtkPolyDataMapper();fm.SetInputConnection(floor.GetOutputPort());fa=vtk.vtkActor();fa.SetMapper(fm);fa.GetProperty().SetColor(.19,.22,.24);fa.GetProperty().SetAmbient(.45);renderer.AddActor(fa)
    camera=renderer.GetActiveCamera();camera.SetPosition(*(center+scale*np.array([1.45,.65,2.4])));camera.SetFocalPoint(*center);camera.SetViewUp(0,1,0);camera.ParallelProjectionOn();camera.SetParallelScale(scale*.63);renderer.ResetCameraClippingRange();renderer.AutomaticLightCreationOff()
    for position,intensity in [([1.5,2.2,2],.85),([-1.8,.8,1],.38),([.5,1.5,-2],.6)]:
        light=vtk.vtkLight();light.SetLightTypeToSceneLight();light.SetPosition(*(center+scale*np.array(position)));light.SetFocalPoint(*center);light.SetIntensity(intensity);renderer.AddLight(light)
    window=vtk.vtkRenderWindow();window.SetOffScreenRendering(1);window.AddRenderer(renderer);window.SetSize(640,640);window.SetMultiSamples(4);window.Render();image=vtk.vtkWindowToImageFilter();image.SetInput(window);image.Update();writer=vtk.vtkPNGWriter();writer.SetFileName(str(target));writer.SetInputConnection(image.GetOutputPort());writer.Write();window.Finalize()

if __name__=='__main__':preview(Path(sys.argv[1]),Path(sys.argv[2]),'--basecolor' in sys.argv[3:])
