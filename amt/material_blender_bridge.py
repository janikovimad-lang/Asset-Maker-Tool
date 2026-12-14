"""Blender-side offline material operations; no AMT imports."""
import sys,json,math
from pathlib import Path
import bpy
from mathutils import Vector


def render_with_fallback(scene):
    try:
        bpy.ops.render.render(write_still=True)
    except RuntimeError as exc:
        if 'OpenImageDenoise' not in str(exc) or not scene.cycles.use_denoising:
            raise
        print('AMT: OpenImageDenoise unavailable; retrying without denoising', flush=True)
        scene.cycles.use_denoising = False
        bpy.ops.render.render(write_still=True)
        print('AMT_DENOISE_FALLBACK', flush=True)


def clear():
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)


def ao(dest,p):
    clear();bpy.ops.import_scene.gltf(filepath=p['source']);objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
    if len(objs)!=1: raise ValueError('AO bake requires exactly one mesh')
    obj=objs[0]; uv=obj.data.uv_layers.active
    if uv is None or any(not(-1e-5<=c.uv.x<=1.00001 and -1e-5<=c.uv.y<=1.00001) for c in uv.data):raise ValueError('UVs must be in 0..1')
    bpy.ops.object.select_all(action='DESELECT');obj.select_set(True);bpy.context.view_layer.objects.active=obj
    mat=bpy.data.materials.new('AO target');mat.use_nodes=True;obj.data.materials.clear();obj.data.materials.append(mat)
    for face in obj.data.polygons:face.material_index=0
    image=bpy.data.images.new('ao',width=p['size'],height=p['size'],alpha=False);image.colorspace_settings.name='Non-Color'
    node=mat.node_tree.nodes.new('ShaderNodeTexImage');node.image=image;mat.node_tree.nodes.active=node
    scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=p['samples'];scene.render.bake.margin=p['margin'];scene.render.bake.use_selected_to_active=False
    bpy.ops.object.bake(type='AO');image.filepath_raw=str(dest);image.file_format='PNG';image.save()


def swatch(dest,p):
    clear();scene=bpy.context.scene
    plane=p.get('shape')=='plane'
    if plane:
        bpy.ops.mesh.primitive_plane_add(size=2)
    else:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=96,ring_count=64,radius=1)
    obj=bpy.context.object
    for face in obj.data.polygons:face.use_smooth=not plane
    for loop in obj.data.uv_layers.active.data:
        loop.uv *= p.get('repeats',1)
    mat=bpy.data.materials.new('PBR swatch');mat.use_nodes=True;obj.data.materials.append(mat);nodes=mat.node_tree.nodes;links=mat.node_tree.links;bs=nodes.get('Principled BSDF')
    def tex(name,color):
        node=nodes.new('ShaderNodeTexImage');node.image=bpy.data.images.load(p['maps'][name]);node.image.colorspace_settings.name=color;return node
    base=tex('basecolor','sRGB')
    links.new(base.outputs['Color'],bs.inputs['Base Color'])
    mode=p.get('alpha_mode','OPAQUE')
    if mode=='MASK':
        clip=nodes.new('ShaderNodeMath')
        clip.operation='LESS_THAN'
        clip.inputs[1].default_value=p['alpha_cutoff']
        links.new(base.outputs['Alpha'],clip.inputs[0])
        invert=nodes.new('ShaderNodeMath')
        invert.operation='SUBTRACT'
        invert.inputs[0].default_value=1
        links.new(clip.outputs[0],invert.inputs[1])
        links.new(invert.outputs[0],bs.inputs['Alpha'])
    elif mode=='BLEND':
        links.new(base.outputs['Alpha'],bs.inputs['Alpha'])
    if 'emission' in p['maps']:
        links.new(tex('emission','sRGB').outputs['Color'],bs.inputs['Emission Color'])
        bs.inputs['Emission Strength'].default_value=1
    packed=tex('orm','Non-Color');sep=nodes.new('ShaderNodeSeparateColor');links.new(packed.outputs['Color'],sep.inputs['Color']);links.new(sep.outputs['Green'],bs.inputs['Roughness']);links.new(sep.outputs['Blue'],bs.inputs['Metallic'])
    if 'normal' in p['maps']:
        normal=nodes.new('ShaderNodeNormalMap');links.new(tex('normal','Non-Color').outputs['Color'],normal.inputs['Color']);links.new(normal.outputs['Normal'],bs.inputs['Normal'])
    def area(name,loc,energy,size):
        data=bpy.data.lights.new(name,'AREA');data.energy=energy;data.shape='DISK';data.size=size;ob=bpy.data.objects.new(name,data);scene.collection.objects.link(ob);ob.location=loc;ob.rotation_euler=(-ob.location).to_track_quat('-Z','Y').to_euler()
    azimuth=math.radians(p.get('light_angle',0))
    c,s=math.cos(azimuth),math.sin(azimuth)
    area('Key',(3*c+4*s,3*s-4*c,1.8 if plane else 4),500,2 if plane else 3)
    area('Fill',(-4,-2,1.5),120 if plane else 300,4)
    if not plane:area('Rim',(1,3,3),650,2.5)
    scene.world=bpy.data.worlds.new('Studio');scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.24,.24,.24,1);scene.world.node_tree.nodes['Background'].inputs[1].default_value=.45
    camera=bpy.data.objects.new('Camera',bpy.data.cameras.new('Camera'));scene.collection.objects.link(camera);camera.location=(0,-.7,5) if plane else (0,-5,1.2);camera.rotation_euler=(-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.type='ORTHO';camera.data.ortho_scale=2.35;scene.camera=camera
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=p['samples'];scene.cycles.use_denoising=True;scene.render.resolution_x=scene.render.resolution_y=p['resolution'];scene.render.resolution_percentage=100;scene.render.film_transparent=True;scene.render.image_settings.file_format='PNG';scene.render.filepath=str(dest);render_with_fallback(scene)

if __name__=='__main__':
    action,dest,data=sys.argv[sys.argv.index('--')+1:];{'ao':ao,'swatch':swatch}[action](Path(dest),json.loads(data))
