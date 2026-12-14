"""Fluid asset production: coherent maps, authored mesh, pool cache and integration contract."""
import numpy as np
from PIL import Image,ImageDraw
from .common import Recipe,fields,number,integer,require,json_write,json_read
from .images import atlas
from .glb import Writer,inspect
from .geometry import Mesh
from .fluid_surface import appearance,surface_frame,u8
from .fluid_motion import properties,path_mesh,simulate_pool,droplets,_droplet_positions
from .fluid_decode_contract import _map_contract, _timeline_contract, _validate_png
from .vfx_artwork import check


def save_atlas(out,images,cols,pad,mode):
    a,rect=atlas([Image.fromarray(x) for x in images],pad,cols);a.convert(mode).save(out);return rect,list(a.size)


def depth_atlas(out,heights,cols,pad,scale):
    n=heights[0].shape[0];tile=n+2*pad;result=np.zeros((((len(heights)+cols-1)//cols)*tile,cols*tile),np.uint16)
    for i,h in enumerate(heights):
        x=i%cols*tile;y=i//cols*tile;result[y:y+tile,x:x+tile]=np.pad(np.uint16(np.clip(h/scale,0,1)*65535+.5),pad,mode='edge')
    Image.fromarray(result).save(out)


def pool_mesh(extent):
    x,z=np.array(extent)/2;return Mesh(np.array([[-x,0,-z],[x,0,-z],[-x,0,z],[x,0,z]]),np.tile([0.,1.,0.],(4,1)),np.array([[0.,0.],[1,0],[0,1],[1,1]]),np.array([[0,2,1],[1,2,3]])).validate()


def compose(ctx,p):
    fields(p,('mode','physical','appearance','path','pool','splash','size','frames','columns','padding','duration_s','seed','material_asset'),('mode',))
    mode=p['mode'];require(mode in ('channel','fall','jet','pool'),'mode must be channel/fall/jet/pool');is_pool=mode=='pool'
    require(('pool' in p)==is_pool and ('path' in p)==(not is_pool),'Specify exactly the matching path or pool configuration')
    n=integer(p.get('size',128),'size',32,256);count=integer(p.get('frames',24),'frames',4,64);cols=integer(p.get('columns',6),'columns',1,32);pad=integer(p.get('padding',4),'padding',1,16);check(n,count,cols,pad);require(n*n*count<=5_000_000,'Fluid map work budget exceeded')
    duration=number(p.get('duration_s',2),'duration_s',.1,60);fps=(count-1 if is_pool else count)/duration;require(1<=fps<=120,'Playback fps outside 1..120');seed=integer(p.get('seed',0),'seed',0,2**32-1)
    physical=properties(p.get('physical',{}));style=appearance(p.get('appearance',{}));require(not is_pool or (style['displacement_m']==0 and style['breakup']==0),'Pool already has depth; breakup and ripple displacement are path-only');effective_style={**style,'turbulence':min(1,style['turbulence']*(.6+.8*physical['turbulence'])*(1-.4*physical['cohesion']))}
    source=None
    if 'material_asset' in p:
        name=p['material_asset'];dep=ctx.dependency(name)['metadata'];require(dep['type']=='material','material_asset must name a PBR material dependency');source={}
        for role in ('basecolor','normal'):
            if role in dep['maps']:
                with Image.open(ctx.output.parent/name/dep['maps'][role]) as im:source[role]=np.asarray(im.convert('RGB').resize((n,n),Image.Resampling.BILINEAR),dtype=float)/255
    if is_pool:
        pool,heights,flows,ledger,sim=simulate_pool(p['pool'],physical,n,count,duration);mesh=pool_mesh(pool['extent_m']);motion={'pool':pool,'solver':sim,'ledger':ledger,'mode':'finite_cache','end_behavior':'hold last frame; do not loop a filling cache'};origin=[(pool['source_uv'][0]-.5)*pool['extent_m'][0],0,(pool['source_uv'][1]-.5)*pool['extent_m'][1]];speed_scale=max(.001,max(float(np.max(abs(f))) for f in flows));tile_m=None
        require(any(h.max()>1e-5 for h in heights),'Pool cache is invisible (no meaningful depth)')
    else:
        mesh,curve,path=path_mesh(mode,p['path'],physical);tile_m=physical['speed_m_s']*duration
        # Convert normalized length UV to repeating physical longitudinal tile coordinate.
        uv=mesh.uv.copy();uv[:,1]*=curve.length/tile_m;mesh=Mesh(mesh.positions,mesh.normals,uv,mesh.triangles).validate();origin=path['sink_xyz_m'];speed_scale=physical['speed_m_s']*1.6;motion={'path':path,'mode':'steady_periodic_advection','tile_length_m':tile_m,'end_behavior':'replenish at source and remove at sink; runtime responsibility','nominal_flux_m3_s':physical['speed_m_s']*path['width_m']*path['depth_m']*(2/3 if mode=='channel' else np.pi/4),'flux_note':'nominal geometric section, not measured conservation or a prescribed hydraulic solution'}
    if not is_pool:motion['flow_model']='periodic local velocity field; artistic approximation, not hydraulic simulation'
    layers={k:[] for k in ('color','normal','masks','emission','flow','ripple')};height_scale=pool['max_depth_m'] if is_pool else None
    spacing=(pool['extent_m'][1]/n,pool['extent_m'][0]/n) if is_pool and pool.get('physical_normals') else None
    for i in range(count):
        phase=i/(count-1 if is_pool else count);wet=None;depth=None
        if is_pool:depth=heights[i];wet=np.clip(depth/.001,0,1)
        q=surface_frame(n,phase,effective_style,seed,pool=is_pool,wet=wet,depth=depth,source=source,depth_spacing=spacing)
        for k,a in q.items():layers[k].append(a)
        from .liquid_fields import path_velocity
        f=flows[i] if is_pool else path_velocity(n,phase,physical,seed);mag=np.linalg.norm(f,axis=-1);layers['flow'].append(u8(np.dstack([.5+.5*f/speed_scale,np.clip(mag/(np.sqrt(2)*speed_scale),0,1)])))
    files={'color':'atlas.png','normal':'normal.png','masks':'masks.png','flow':'flow.png'}
    if style['emission_strength']>0:files['emission']='emission.png'
    rect,size=save_atlas(ctx.output/files['color'],layers['color'],cols,pad,'RGBA')
    for k in files:
        if k!='color':save_atlas(ctx.output/files[k],layers[k],cols,pad,'RGB')
    if is_pool:files['height']='height.png';depth_atlas(ctx.output/'height.png',heights,cols,pad,height_scale)
    elif style['displacement_m']>0:files['ripple']='ripple.png';depth_atlas(ctx.output/'ripple.png',layers['ripple'],cols,pad,1.)
    require(any(np.any(a[...,3]) for a in layers['color']),'Fluid is entirely invisible')
    # Static geometry proxy deliberately does not pretend to include animated liquid shaders.
    w=Writer();w.add('fluid_surface',mesh,{'name':'fluid_proxy','color':[*style['color'],style['opacity']],'roughness':style['roughness'],'metallic':0,'double_sided':True,'alpha_mode':'BLEND' if style['opacity']<1 else 'OPAQUE'});w.write(ctx.output/'surface.glb');metrics=inspect(ctx.output/'surface.glb')
    splash=None
    if 'splash' in p:
        sp=dict(p['splash']);spawn=sp.pop('origin','sink' if not is_pool else 'source');require(spawn in ('source','sink') if isinstance(spawn,str) else isinstance(spawn,list),'Splash origin must be source, sink or XYZ');
        if isinstance(spawn,str):
            require(not is_pool or spawn=='source','Pool has no path sink; use XYZ for a drain emitter');spawn=origin if is_pool or spawn=='sink' else motion['path']['source_xyz_m']
        from .common import vec
        splash=droplets(sp,physical,seed,vec(spawn,3,'splash origin',-1000,1000),period=None if is_pool else duration);json_write(ctx.output/'droplets.json',splash)
        # Generic dielectric/emissive droplet sprites. Geometry-free, no particle engine.
        imgs=[];y,x=np.mgrid[-1:1:complex(64),-1:1:complex(64)];rng=np.random.default_rng(seed)
        for i in range(8):
            a=rng.uniform(-.6,.6);u=x*np.cos(a)+y*np.sin(a);v=-x*np.sin(a)+y*np.cos(a);r=np.hypot(u/.48,v/rng.uniform(.57,.84));nz=np.sqrt(np.clip(1-r*r,0,1));fres=(1-nz)**5;highlight=np.clip(-.45*u-.45*v+.8*nz,0,1)**24;rgb=np.clip(np.asarray(style['color'])*(.7+.3*nz[...,None])+fres[...,None]*.45+highlight[...,None]*.65+np.asarray(style['emission_color'])*min(style['emission_strength'],1)*.55,0,1);alpha=np.clip((1-r)*12,0,1)*np.maximum(style['opacity'],.15+.7*fres+.5*highlight);imgs.append(Image.fromarray(u8(np.dstack([rgb,alpha]))))
        a,r=atlas(imgs,2,4);a.save(ctx.output/'droplets.png');splash={'file':'droplets.json','atlas':'droplets.png','sprites':r,'size':list(a.size)}
    contract={'schema':1,'kind':'liquid_authoring','mode':mode,'coordinate_system':{'units':'metres','up':'+Y','uv':'top-left U right V down; for paths V increases downstream','pool_axes':'U=+X, V=+Z'},'physical':physical,'kinematic_viscosity_m2_s':physical['viscosity_pa_s']/physical['density_kg_m3'],'appearance':style,'material_source':p.get('material_asset'),'mesh':{'file':'surface.glb','role':'static proxy; assign custom liquid material'},'maps':files,'frames':rect,'size':size,'sample_times_s':[i/fps for i in range(count)],'sample_span_s':duration,'fps':fps,'loop':not is_pool,'motion':motion,'splash':splash,'flow_encoding':{'RG':'linear; component_m_s = (channel/255*2-1)*scale; quantization <= scale/255','B':'magnitude / (sqrt(2)*scale)','scale_m_s':speed_scale,'axes':'pool X,Z' if is_pool else 'path UV transverse,longitudinal; authored mean speed along V'},'ripple_encoding':{'amplitude_m':style['displacement_m'],'format':'uint16 linear; signed displacement_m = (sample/65535*2-1)*amplitude_m'} if 'ripple' in files else None,'height_encoding':{'scale_m':height_scale,'format':'uint16 linear; depth_m = sample/65535*scale_m'} if is_pool else None,'shader_setup':{'base_color':'sRGB atlas straight alpha; no lighting baked','normal':'linear tangent-space RGB; +V image convention, invert green if engine convention requires; compute tangent basis','masks':'linear RGB: R foam, G crust, B emission weight; foam/crust already included in color','emission':'sRGB tint atlas (if present) times emission_strength in target linear shader; not baked into basecolor','displacement':'optional ripple map for signed surface displacement on a subdivided mesh; breakup is baked into alpha, not real fragmentation','surface':'dielectric Fresnel from IOR; roughness from appearance, blend foam/crust toward rough surface as desired','transmission':'target engine scene-color/refraction and depth-dependent Beer-Lambert absorption; not included in GLB or atlas','animation':'sample matched frame rectangles with tile-local UV; wrap path UV before atlas lookup; clamp pool UV; interpolate decoded adjacent frames; do not additionally advect already animated maps','pool':'discard dry pixels with decoded height threshold; use height for displacement and pool boundary; last frame holds at sample_span_s (extra display frame is a hold)','transparency':'straight alpha; choose engine sorting/depth strategy and avoid double premultiplication','runtime':'engine implements time, source/sink, collision, dynamic accumulation if desired, particles and refraction. No AMT runtime.'},'limitations':['Prescribed path is not a hydraulic solution; no collision or automatic terrain routing.','Pool is a finite conservative height-diffusion cache with optional static obstacle polygons and bed elevations, not Navier-Stokes or interactive wetting.','Jet centerline is ballistic without drag; droplet velocities are suggestions, not simulated collision trajectories.','Density and viscosity are independent; only pool mobility uses an approximate kinematic-viscosity relation. Path speed is explicitly authored.','No engine-specific shader, HDR emission image, ray-traced refraction or artistic approval.']}
    contract['decode']=_map_contract(contract)
    contract['timeline']=_timeline_contract(contract)
    json_write(ctx.output/'integration.json',contract)
    return {'type':'flipbook','file':'atlas.png','size':size,'frames':rect,'fps':fps,'loop':not is_pool,'alpha':'straight','color_space':'sRGB','metrics':metrics,'fluid_authoring':{'integration':'integration.json','mode':mode,'maps':files,'mesh':'surface.glb','pool':is_pool},'provenance':{'method':'offline authored path / ballistic jet / conservative height diffusion + periodic procedural surface maps','seed':seed}}


def inspect_fluid(directory):
    from pathlib import Path
    from .common import safe_relative
    base=Path(directory).resolve();meta=json_read(base/'asset.json');require('fluid_authoring' in meta,'Expected fluid asset');details,warnings=audit_fluid(base,meta,lambda n:safe_relative(base,n));return {'details':details,'warnings':warnings,'artistic_approval':'not assessed'}


def audit_fluid(base,meta,output):
    f=meta['fluid_authoring'];c=json_read(output(f['integration']));require(c['mode']==f['mode'] and c['maps']==f['maps'] and c['frames']==meta['frames'] and c['size']==meta['size'] and c['fps']==meta['fps'] and c['loop']==meta['loop'],'Fluid integration metadata mismatch');g=inspect(output(f['mesh']));require(g['scene_triangles']==meta['metrics']['scene_triangles'],'Fluid mesh triangle mismatch')
    decode=c.get('decode')
    if decode is not None:
        require(decode==_map_contract(c) and c['timeline']==_timeline_contract(c),'Fluid decode or timeline mismatch')
    data={}
    for k,name in c['maps'].items():
        if decode is not None:
            _validate_png(output(name),decode['roles'][k])
        with Image.open(output(name)) as im:
            require(list(im.size)==meta['size'],'Fluid atlas dimensions mismatch');require(im.mode in (('I;16','I') if k in ('height','ripple') else ('RGBA',) if k=='color' else ('RGB',)),'Fluid map encoding mismatch');data[k]=np.asarray(im).copy()
    warnings=[];max_error=0.;height_error=0.;visible=[];frame_colors=[];footprints=[]
    obstacle_mask=None
    if f['pool'] and c['motion']['pool'].get('obstacles_uv'):
        from .fluid_motion import pool_config
        raw={k:v for k,v in c['motion']['pool'].items() if k!='polygon_uv' or v is not None};_,obstacle_mask,*_=pool_config(raw,c['frames'][0]['xywh'][2])
    for i,r in enumerate(c['frames']):
        x,y,w,h=r['xywh'];sl=np.s_[y:y+h,x:x+w];normal=data['normal'][sl]/127.5-1;require(np.max(abs(np.linalg.norm(normal,axis=-1)-1))<.015,'Fluid nonunit normal vectors');visible.append(int(np.count_nonzero(data['color'][sl][...,3])));frame_colors.append(data['color'][sl].astype(np.float32)/255)
        flow=data['flow'][sl]/255.;decoded=(flow[...,:2]*2-1);magnitude=np.linalg.norm(decoded,axis=-1)/np.sqrt(2);require(np.max(abs(magnitude-flow[...,2]))<=.009,'Flow magnitude encoding mismatch')
        if not f['pool']:
            if c['motion'].get('flow_model'):require(np.all(decoded[...,1]>0),'Path velocity must point downstream')
            else:require(np.all(data['flow'][sl][...,0]==128) and np.all(data['flow'][sl][...,1]==255),'Path downstream flow mismatch')
        if f['pool']:
            led=c['motion']['ledger'][i];scale=c['height_encoding']['scale_m'];area=c['motion']['solver']['cell_area_m2'];dep=data['height'][sl]*scale/65535;vol=float(dep.sum()*area);err=abs(vol-led['volume_m3']);height_error=max(height_error,err);require(err<=w*h*area*scale/65535*.51+1e-10,'Quantized pool volume mismatch');bal=abs(led['injected_m3']-led['drained_m3']-led['overflow_m3']-led['volume_m3']);max_error=max(max_error,bal);require(bal<1e-8*max(1,led['injected_m3']),'Pool mass ledger mismatch');require(vol<=c['motion']['pool']['capacity_m3']+w*h*area*scale/65535*.51,'Pool exceeds capacity');require(not np.any((dep>.001/(510*c['appearance']['opacity'])+scale/65535)&(data['color'][sl][...,3]==0)),'Wet depth without visible alpha')
            if obstacle_mask is not None:require(np.all(dep[~obstacle_mask]==0),'Liquid occupies blocked pool cell')
            wet=dep>max(1e-5,scale/65535)
            visible_wet=data['color'][sl][...,3]>0
            yy,xx=np.where(wet)
            footprints.append({'frame':i,'time_s':c['sample_times_s'][i],'wet_area_m2':float(wet.sum()*area),
                               'alpha_area_m2':float(visible_wet.sum()*area),
                               'both_area_m2':float(np.count_nonzero(wet & visible_wet)*area),
                               'wet_rect_px':[int(xx.min()),int(yy.min()),int(xx.max()-xx.min()+1),int(yy.max()-yy.min()+1)] if len(xx) else None,
                               'decoded_volume_m3':vol})
    require(any(visible),'Invisible fluid cache');require(not f['pool'] or not c['loop'],'Pool accumulation cannot loop')
    if c['splash']:
        s=c['splash'];d=json_read(output(s['file']));v=np.asarray(d['initial_velocities_xyz_m_s']);require(v.ndim==2 and v.shape[1]==3 and np.isfinite(v).all() and len(v)==len(d['spawn_phase_s'])==len(d['radius_scales']),'Droplet data mismatch');
        if d.get('schedule')=='transport':
            require(c['loop'] and d['period_s']==c['sample_span_s'] and np.all((np.asarray(d['spawn_phase_s'])>=0)&(np.asarray(d['spawn_phase_s'])<d['period_s'])),'Droplet timing mismatch')
        if 'trajectories' in d:
            tr=d['trajectories'];ts=np.asarray(tr['time_since_spawn_s'],dtype=float)
            require(ts.ndim==1 and 2<=len(ts)<=32 and ts[0]==0 and ts[-1]==d['lifetime_s'] and np.all(np.diff(ts)>0),'Invalid trajectory times')
            expected=_droplet_positions(d,np.broadcast_to(ts,(len(v),len(ts))))
            actual=np.asarray(tr['positions_xyz_m'])
            require(actual.shape==expected.shape and np.allclose(actual,expected,rtol=0,atol=1e-10),'Droplet trajectory mismatch')
        with Image.open(output(s['atlas'])) as im:require(im.mode=='RGBA' and list(im.size)==s['size'],'Droplet atlas mismatch')
    deltas=[float(np.mean(abs(b-a))) for a,b in zip(frame_colors,frame_colors[1:])];seam=float(np.mean(abs(frame_colors[-1]-frame_colors[0]))) if c['loop'] else None
    if seam is not None and seam>max(.04,3*np.median(deltas)):warnings.append('Loop boundary has unusually large color-frame delta; review temporal continuity')
    return {'temporal_color_delta_mean':float(np.mean(deltas)),'loop_boundary_delta':seam,'mesh_triangles':g['scene_triangles'],'visible_pixels':visible,'max_mass_balance_error_m3':max_error if f['pool'] else None,'max_quantized_volume_error_m3':height_error if f['pool'] else None,'pool_footprints':footprints if f['pool'] else None,'integration':'validated map layout; runtime not assessed'},warnings


RECIPES=[Recipe('fluid.compose','Offline liquid artwork, authored channels/falls/ballistic jets or conservative pool cache; synchronized maps, GLB and engine-neutral integration manifest.',{'mode':'channel/fall/jet/pool','physical':'independent density, viscosity, speed and gravity','appearance':'color, dielectric response, foam, crust, emission and absorption','path':'path or ballistic geometry; required except pool','pool':'bounded volume accumulation; pool only','splash':'optional droplet emitter samples and sprite atlas','size':'32..256','frames':'4..64','columns':'1..32','padding':'1..16','duration_s':'.1..60; fps 1..120','seed':'uint32','material_asset':'optional declared PBR material dependency; color and normal retiled into the liquid'},compose)]
