"""Optional CadQuery solid authoring: real cut/union/intersection and edge finishing."""
import numpy as np
from .common import Recipe, fields, require, vec, number
from .mesh_tools import triangulate
from .geometry import Mesh
from .models import material
from .glb import Writer, inspect
from .surface_layout import _select_regions
from .surface_binding import _binding, _write_layout


def solid_primitive(cq,p):
    require(isinstance(p,dict),'Solid primitive must be object');kind=p.get('shape')
    schemas={'box':('size',),'cylinder':('radius','height'),'sphere':('radius',),'extrude':('polygon','height')}
    require(kind in schemas,'Unsupported solid primitive: '+str(kind));dims=schemas[kind]
    fields(p,('shape','position','rotation',*dims),('shape',*dims))
    if kind=='box':
        x,y,z=np.array(vec(p['size'],3,'size',.001,100))*1000;s=cq.Solid.makeBox(x,y,z,cq.Vector(-x/2,-y/2,-z/2))
    elif kind=='cylinder':
        r=number(p['radius'],'radius',.0005,100)*1000;h=number(p['height'],'height',.001,100)*1000;s=cq.Solid.makeCylinder(r,h,cq.Vector(0,-h/2,0),cq.Vector(0,1,0))
    elif kind=='sphere':
        r=number(p['radius'],'radius',.001,100)*1000;s=cq.Solid.makeSphere(r,angleDegrees1=-90,angleDegrees2=90)
    else:
        poly,_=triangulate(p['polygon']);h=number(p['height'],'height',.001,100)*1000
        wire=cq.Wire.makePolygon([cq.Vector(x*1000,-h/2,z*1000) for x,z in poly],close=True)
        s=cq.Solid.extrudeLinear(wire,[],cq.Vector(0,h,0))
    for axis,angle in zip(np.eye(3),vec(p.get('rotation',[0,0,0]),3,'rotation')):
        if angle:s=s.rotate((0,0,0),tuple(axis),angle)
    s=s.translate(tuple(np.array(vec(p.get('position',[0,0,0]),3,'position',-100,100))*1000))
    require(s.isValid() and s.Volume()>1e-6,'Invalid solid primitive');return s


def tessellate_solid(shape,tolerance,angular,tile):
    """Tessellate B-rep faces, preserving analytical surface normals where available.

    Per-triangle dominant-axis metric projection, not a production UV unwrap.
    """
    # CadQuery's default mesh() uses relative deflection. The public contract
    # of this recipe is absolute millimetres. Mesh the complete B-rep together
    # and reuse its shared edge discretization rather than remeshing each face.
    import cadquery as cq
    from OCP.BRepTools import BRepTools
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.BRep import BRep_Tool
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopAbs import TopAbs_REVERSED
    BRepTools.Clean_s(shape.wrapped)
    mesher=BRepMesh_IncrementalMesh(shape.wrapped,tolerance,False,angular,False)
    require(mesher.IsDone(),'CAD absolute tessellation failed')
    positions=[];normals=[];uv=[];skipped=0;fallback=0
    for face in shape.Faces():
        loc=TopLoc_Location();poly=BRep_Tool.Triangulation_s(face.wrapped,loc)
        require(poly is not None and poly.NbNodes()>0 and poly.NbTriangles()>0,'CAD face produced no tessellation')
        require(len(positions)//3+poly.NbTriangles()<=500_000,'Solid tessellation triangle limit exceeded')
        transform=loc.Transformation();reverse=face.wrapped.Orientation()==TopAbs_REVERSED
        vs=[cq.Vector(v.X(),v.Y(),v.Z()) for v in (poly.Node(i).Transformed(transform) for i in range(1,poly.NbNodes()+1))]
        fs=[(t.Value(1)-1,t.Value(3)-1,t.Value(2)-1) if reverse else (t.Value(1)-1,t.Value(2)-1,t.Value(3)-1) for t in poly.Triangles()]
        require(len(positions)//3+len(fs)<=500_000,'Solid tessellation triangle limit exceeded')
        points=np.array([v.toTuple() for v in vs],dtype=float)*.001
        analytic=[]
        for v in vs:
            try:
                n=np.array(face.normalAt(v).toTuple(),dtype=float);length=np.linalg.norm(n)
                analytic.append(n/length if np.isfinite(n).all() and length>1e-9 else None)
            except Exception:analytic.append(None)
        for ids in fs:
            q=points[list(ids)].copy();cross=np.cross(q[1]-q[0],q[2]-q[0]);length=np.linalg.norm(cross)
            if length<=1e-12:skipped+=1;continue
            direction=cross/length;ns=[analytic[i] for i in ids]
            # CAD tessellation follows face orientation; handle singular normals locally.
            if any(n is None for n in ns) or np.dot(np.mean(ns,axis=0),direction)<=1e-7:
                ns=np.tile(direction,(3,1));fallback+=1
            else:ns=np.array(ns)
            # Use a metric planar chart per triangle; select the dominant projection plane.
            axis=int(np.argmax(np.abs(direction)));a=(axis+1)%3;b=(axis+2)%3
            if direction[axis]<0:a,b=b,a
            positions.extend(q);normals.extend(ns);uv.extend(q[:,[a,b]]/tile)
    require(positions,'Empty solid tessellation');p=np.array(positions);m=Mesh(p,np.array(normals),np.array(uv),np.arange(len(p)).reshape(-1,3)).validate()
    return m,{'degenerate_cad_triangles_skipped':skipped,'flat_normal_fallback_triangles':fallback}


def solid(ctx,p):
    fields(p,('base','operations','edge_finish','allow_disconnected','tolerance_mm','angular_tolerance','tile_m','material','origin','surfaces'),('base',))
    import cadquery as cq
    allow=p.get('allow_disconnected',False);require(type(allow) is bool,'allow_disconnected must be boolean')
    tolerance=number(p.get('tolerance_mm',.1),'tolerance_mm',.005,10);angular=number(p.get('angular_tolerance',.15),'angular_tolerance',.01,1);tile=number(p.get('tile_m',1),'tile_m',.001,100)
    shape=solid_primitive(cq,p['base']);ops=p.get('operations',[]);require(isinstance(ops,list) and len(ops)<=32,'Maximum 32 Boolean operations');history=[]
    def validate(s):
        solids=s.Solids();require(s.isValid() and solids and s.Volume()>1e-6,'Boolean/edge operation produced an invalid or empty solid');require(allow or len(solids)==1,'Disconnected result; explicitly allow_disconnected to keep all solids');return len(solids)
    for i,op in enumerate(ops):
        fields(op,('operation','tool'),('operation','tool'));kind=op['operation'];require(kind in ('difference','union','intersection'),'Unknown Boolean operation');tool=solid_primitive(cq,op['tool']);before=shape.Volume()
        shape={'difference':shape.cut,'union':shape.fuse,'intersection':shape.intersect}[kind](tool).clean();n=validate(shape);after=shape.Volume();history.append({'index':i,'operation':kind,'volume_before_m3':before*1e-9,'volume_after_m3':after*1e-9,'solid_count':n,'volume_changed':bool(abs(after-before)>max(1e-6,before*1e-9))})
    finish=p.get('edge_finish');finish_report=None
    if finish is not None:
        fields(finish,('kind','radius','edges'),('kind','radius'));kind=finish['kind'];require(kind in ('fillet','chamfer'),'Unknown edge finish');r=number(finish['radius'],'radius',.0001,10)*1000;filter=finish.get('edges','all');require(filter in ('all','linear','circular'),'Unknown edge selector');count=0;finished=[]
        for s in shape.Solids():
            edges=[e for e in s.Edges() if filter=='all' or e.geomType()=={'linear':'LINE','circular':'CIRCLE'}.get(filter)];require(edges,'Edge selector matched no edges');count+=len(edges)
            finished.append((s.fillet(r,edges) if kind=='fillet' else s.chamfer(r,None,edges)).clean())
        shape=finished[0] if len(finished)==1 else cq.Compound.makeCompound(finished);validate(shape);finish_report={'kind':kind,'radius_m':r*.001,'selector':filter,'edges':count}
    count=validate(shape)
    # Use B-rep geometry rather than a triangulation-inflated CAD bounding box.
    from OCP.BRepBndLib import BRepBndLib
    from OCP.Bnd import Bnd_Box
    bb=Bnd_Box();BRepBndLib.AddOptimal_s(shape.wrapped,bb,False,False);brep_bounds=np.array(bb.Get()).reshape(2,3)*.001
    mesh,tess=tessellate_solid(shape,tolerance,angular,tile);lo=mesh.positions.min(0);hi=mesh.positions.max(0);origin=p.get('origin','ground');require(origin in ('authored','center','ground'),'Invalid origin');shift=np.zeros(3) if origin=='authored' else -(lo+hi)/2
    if origin=='ground':shift[1]=-lo[1]
    w=Writer()
    base=p.get('material','steel')
    layout=None
    if 'surfaces' in p or isinstance(base,dict) and {'source','emissive_factor','double_sided'} & base.keys():
        spec=p.get('surfaces',{})
        fields(spec,('regions','slots','uv'))
        labels,regions=_select_regions(ctx,mesh,np.full(len(mesh.triangles),'surface',dtype=object),spec.get('regions',[]))
        slots=spec.get('slots',{})
        uv=spec.get('uv',{})
        require(isinstance(slots,dict) and set(slots)<=set(labels),'Unknown solid material slot')
        require(isinstance(uv,dict) and set(uv)<=set(labels)|{'*'},'Unknown solid UV slot')
        bindings={slot:_binding(ctx,slots.get(slot,base),{}) for slot in set(labels)}
        mi,records=_write_layout(w,'solid',mesh,labels,bindings,uv)
        w.doc['nodes'].append({'name':'solid','mesh':mi,'translation':shift.tolist()})
        w.doc['scenes'][0]['nodes'].append(0)
        layout={'node':0,'slots':records,'regions':regions}
    else:
        w.add('solid',mesh,material(ctx,base),shift)
    w.write(ctx.output/'model.glb');m=inspect(ctx.output/'model.glb');source_lo=brep_bounds[0]+shift;source_hi=brep_bounds[1]+shift
    require(np.allclose(m['bounds']['min'],source_lo,atol=max(tolerance*.002,2e-6),rtol=0) and np.allclose(m['bounds']['max'],source_hi,atol=max(tolerance*.002,2e-6),rtol=0),'CAD tessellation bounds mismatch')
    return {'type':'model','file':'model.glb','units':'m','up':'+Y','front':'+Z','origin':origin,'bounds':m['bounds'],'metrics':m,'rest_pose_only':True,'cad_source_bounds':{'min':source_lo.tolist(),'max':source_hi.tolist(),'tolerance_m':tolerance*.001},**({'material_layout':layout} if layout else {}),'solid_authoring':{'solid_count':count,'volume_m3':shape.Volume()*1e-9,'operations':history,'edge_finish':finish_report,'tessellation':tess},'limitations':['Optional CadQuery B-rep; boolean/edge failure aborts rather than substituting approximate geometry. Edge filters are broad, not persistent topological names. UV is per-triangle metric projection, not a continuous unwrap; inspect before using textures. No manufacturing or engineering certification.']}


RECIPES=[Recipe('model.solid','Author solid geometry with real Boolean cut/union/intersection, optional fillet or chamfer, and CadQuery tessellation.',{'base':'box/cylinder/sphere/extrude with authored dimensions and transform','operations':'0..32 {operation,tool}','edge_finish':'optional {kind,radius,edges}','allow_disconnected':'boolean; default false','tolerance_mm':'0.005..10','angular_tolerance':'0.01..1','tile_m':'metric UV projection','material':'PBR preset, inline or declared material dependency','surfaces':'optional region selectors, region slots and UV charts on final CAD faces','origin':'ground/center/authored'},solid,('cadquery',))]
