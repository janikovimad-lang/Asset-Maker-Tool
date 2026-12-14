"""Blender-side modeling implementation (no AMT dependencies)."""
import bpy, math, sys, json
from pathlib import Path
from mathutils import Vector, Matrix, Euler

# AMT +Y up, +Z front -> Blender +Z up, -Y front.
AXIS=Matrix(((1,0,0),(0,0,-1),(0,1,0)))

def activate(o):
    bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o

def clear():
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)

def primitive(p):
    if p['shape']=='box':
        bpy.ops.mesh.primitive_cube_add(size=1);o=bpy.context.object;o.scale=(p['size'][0],p['size'][2],p['size'][1]);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    elif p['shape']=='cylinder':bpy.ops.mesh.primitive_cylinder_add(vertices=p['segments'],radius=p['radius'],depth=p['height']);o=bpy.context.object
    else:bpy.ops.mesh.primitive_uv_sphere_add(segments=p['segments'],ring_count=max(8,p['segments']//2),radius=p['radius']);o=bpy.context.object
    o.location=AXIS@Vector(p['position']);r=Euler(tuple(math.radians(x) for x in p['rotation']),'XYZ').to_matrix();o.rotation_euler=(AXIS@r@AXIS.inverted()).to_euler();bpy.context.view_layer.update();return o

def export(path, selected=False):
    bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=selected,export_yup=True,export_tangents=True,export_animations=False,export_cameras=False,export_lights=False)

def boolean(dest,p):
    clear();base=primitive(p['base']);base.name='solid'
    for op in p['operations']:
        tool=primitive(op['tool']);activate(base);mod=base.modifiers.new('CSG','BOOLEAN');mod.solver='EXACT';mod.operation=op['operation'].upper();mod.object=tool;bpy.ops.object.modifier_apply(modifier=mod.name);bpy.data.objects.remove(tool,do_unlink=True)
        if not base.data.polygons:raise ValueError('CSG resulted in empty geometry')
    activate(base)
    if p['bevel']:
        m=base.modifiers.new('edge_bevel','BEVEL');m.width=p['bevel'];m.segments=p['bevel_segments'];m.limit_method='ANGLE';bpy.ops.object.modifier_apply(modifier=m.name)
        for face in base.data.polygons:face.use_smooth=True
        m=base.modifiers.new('weighted_normals','WEIGHTED_NORMAL');m.keep_sharp=True;bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(island_margin=.025);bpy.ops.object.mode_set(mode='OBJECT')
    mat=bpy.data.materials.new('solid_surface');mat.use_nodes=True;bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=p['color'];bs.inputs['Metallic'].default_value=p['metallic'];bs.inputs['Roughness'].default_value=p['roughness'];base.data.materials.clear();base.data.materials.append(mat)
    bpy.context.view_layer.update();pts=[base.matrix_world@v.co for v in base.data.vertices];lo=Vector(tuple(min(v[i] for v in pts) for i in range(3)));hi=Vector(tuple(max(v[i] for v in pts) for i in range(3)))
    if p['origin']!='authored':
        shift=-(lo+hi)/2
        if p['origin']=='ground':shift.z=-lo.z
        base.location+=shift
    export(dest,True)

def lod(dest,p):
    for i,ratio in enumerate(p['ratios'],1):
        clear();bpy.ops.import_scene.gltf(filepath=p['source']);objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
        for o in objs:
            if o.data.users>1:o.data=o.data.copy()
            activate(o);mod=o.modifiers.new('offline_decimation','DECIMATE');mod.ratio=ratio;mod.use_collapse_triangulate=True;bpy.ops.object.modifier_apply(modifier=mod.name)
        export(dest/f'lod{i}.glb')

def normal_bake(dest,p):
    clear()
    def load(path):
        before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=path)
        objs=[o for o in bpy.data.objects if o not in before and o.type=='MESH']
        if len(objs)!=1:raise ValueError('Bake requires exactly one mesh per source')
        return objs[0]
    hi=load(p['high']);lo=load(p['low']);activate(lo)
    uv=lo.data.uv_layers.active
    if uv is None or any(not(-1e-5<=c.uv.x<=1.00001 and -1e-5<=c.uv.y<=1.00001) for c in uv.data):raise ValueError('Low mesh requires UVs in 0..1')
    mat=bpy.data.materials.new('bake_target');mat.use_nodes=True;lo.data.materials.clear();lo.data.materials.append(mat)
    for face in lo.data.polygons:face.material_index=0
    image=bpy.data.images.new('normal_bake',width=p['size'],height=p['size'],alpha=False);image.colorspace_settings.name='Non-Color'
    node=mat.node_tree.nodes.new('ShaderNodeTexImage');node.image=image;mat.node_tree.nodes.active=node
    hi.select_set(True);scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4
    bake=scene.render.bake;bake.use_selected_to_active=True;bake.normal_space='TANGENT';bake.normal_r='POS_X';bake.normal_g='POS_Y';bake.normal_b='POS_Z';bake.max_ray_distance=p['ray_distance'];bake.cage_extrusion=p['cage_extrusion'];bake.margin=p['margin']
    bpy.ops.object.bake(type='NORMAL');image.filepath_raw=str(dest);image.file_format='PNG';image.save()

if __name__=='__main__':
    action,dest,data=sys.argv[sys.argv.index('--')+1:];{'boolean':boolean,'lod':lod,'normal_bake':normal_bake}[action](Path(dest),json.loads(data))
