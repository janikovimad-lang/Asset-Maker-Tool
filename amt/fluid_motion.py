"""Offline prescribed liquid paths, ballistic trajectories and conservative thin-layer pooling."""
import math
import numpy as np
from PIL import Image, ImageDraw
from .common import fields, number, integer, vec, require
from .organic_geometry import Curve, Profile, sweep
from .custom_mesh import mesh_from_arrays


def properties(p):
    fields(p,('density_kg_m3','viscosity_pa_s','speed_m_s','gravity_m_s2','cohesion','turbulence'))
    return {'density_kg_m3':number(p.get('density_kg_m3',1000),'density_kg_m3',1,30000),'viscosity_pa_s':number(p.get('viscosity_pa_s',.001),'viscosity_pa_s',.000001,1e8),'speed_m_s':number(p.get('speed_m_s',1),'speed_m_s',.001,100),'gravity_m_s2':number(p.get('gravity_m_s2',9.81),'gravity_m_s2',0,100),'cohesion':number(p.get('cohesion',.5),'cohesion',0,1),'turbulence':number(p.get('turbulence',.25),'turbulence',0,1)}


def path_mesh(mode,p,physical):
    fields(p,('points','origin','direction','flight_s','width_m','depth_m','profile','steps','sides','up','edge_wave','section'),('width_m','depth_m'))
    width=number(p['width_m'],'width_m',.002,100);depth=number(p['depth_m'],'depth_m',.001,100);steps=integer(p.get('steps',64),'steps',4,256);sides=integer(p.get('sides',16),'sides',6,64)
    if mode=='jet':
        require('points' not in p,'Jet uses origin/direction/flight_s, not points');o=np.array(vec(p.get('origin',[0,0,0]),3,'origin',-1000,1000));d=np.array(vec(p.get('direction',[1,0,0]),3,'direction',-1,1));require(np.linalg.norm(d)>1e-8,'Zero jet direction');d/=np.linalg.norm(d);flight=number(p.get('flight_s',.6),'flight_s',.03,5);t=np.linspace(0,flight,17);points=o+t[:,None]*d*physical['speed_m_s']+np.column_stack([np.zeros_like(t),-.5*physical['gravity_m_s2']*t*t,np.zeros_like(t)])
    else:
        require('points' in p and not set(p)&{'origin','direction','flight_s'},'Path mode requires points only');points=np.array([vec(x,3,'point',-1000,1000) for x in p['points']]);require(2<=len(points)<=64,'2..64 path points')
    d=points[1]-points[0];require(np.linalg.norm(d)>1e-8,'Repeated path point');d/=np.linalg.norm(d);up=np.array(vec(p.get('up',[0,1,0] if abs(d[1])<.9 else [1,0,0]),3,'up'));curve=Curve(points,up)
    # Profile values are full width and depth at normalized curve position. Internal sweep uses radii.
    raw=p.get('profile',[[0,width,depth],[1,width,depth]]);profile=Profile(raw,2,'profile');radii=Profile([[v[0],v[2]/2,v[1]/2] for v in raw],2,'radii')
    section=p.get('section',{})
    fields(section,('skew',) if mode=='channel' else ('lobes','relief','twist_turns'))
    if mode=='channel':
        t=curve.sample(steps);c,a,u,v=curve.frame(t);size=profile(t);x=np.linspace(-1,1,sides+1);wave=number(p.get('edge_wave',.06),'edge_wave',0,.3)
        widths=size[:,0]/2*(1+wave*np.sin(2*np.pi*3*t));positions=c[:,None,:]+x[None,:,None]*widths[:,None,None]*v[:,None,:]+size[:,1,None,None]*(1-x*x)[None,:,None]*u[:,None,:]
        if 'skew' in section:
            skew=number(section['skew'],'section skew',-.85,.85)
            positions+=size[:,1,None,None]*(1-x*x)[None,:,None]*x[None,:,None]*u[:,None,:]*skew
        uv=np.column_stack([np.tile(np.linspace(0,1,sides+1),steps+1),np.repeat(np.linspace(0,1,steps+1),sides+1)]);f=[]
        for i in range(steps):
            for j in range(sides):
                k=i*(sides+1)+j;z=k+sides+1;f.extend([(k,k+1,z),(k+1,z+1,z)])
        # v = tangent x up. cross(v, tangent)=up.
        mesh=mesh_from_arrays(positions.reshape(-1,3),np.asarray(f),uv)
    else:
        require('edge_wave' not in p,'edge_wave only for channel')
        ridges=None
        if section:
            lobes=integer(section.get('lobes',2),'section lobes',1,5)
            relief=number(section.get('relief',.11),'section relief',0,.28)
            twist=number(section.get('twist_turns',0),'section twist_turns',-2,2)
            require(sides>=8*lobes and steps>=8*lobes*abs(twist),'Section is too fine for current steps/sides')
            ridges=(lobes,relief,twist,0)
        mesh=sweep(curve,radii,steps,sides,ridges)
    return mesh,curve,{'length_m':curve.length,'source_xyz_m':points[0].tolist(),'sink_xyz_m':points[-1].tolist(),'points_xyz_m':points.tolist(),'width_m':width,'depth_m':depth,'profile':raw,**({'section':section} if section else {}),'nominal_transit_s':curve.length/physical['speed_m_s'],'shape':'open crowned ribbon' if mode=='channel' else 'elliptic swept tube; end caps not animated'}


def pool_config(p,n):
    fields(p,('extent_m','source_uv','source_radius_m','inflow_m3_s','inflow_until_s','drain_m3_s','drain_uv','drain_radius_m','capacity_m3','max_depth_m','mobility_m2_s','boundary','polygon_uv','slope','physical_normals','obstacles_uv','bed_m','spill_policy'),('extent_m','inflow_m3_s','capacity_m3','max_depth_m'))
    extent=vec(p['extent_m'],2,'extent_m',.05,100);src=vec(p.get('source_uv',[.5,.5]),2,'source_uv',0,1);drain=vec(p.get('drain_uv',src),2,'drain_uv',0,1)
    y,x=np.mgrid[0:n,0:n];x=(x+.5)/n;y=(y+.5)/n
    boundary=p.get('boundary','rectangle');require(boundary in ('rectangle','ellipse','polygon'),'Invalid boundary');mask=np.ones((n,n),bool) if boundary=='rectangle' else ((x-.5)**2+(y-.5)**2<=.25)
    require(('polygon_uv' in p)==(boundary=='polygon'),'polygon_uv required only for polygon boundary')
    if boundary=='polygon':
        pts=p['polygon_uv'];require(isinstance(pts,list) and 3<=len(pts)<=64,'Polygon needs 3..64 vertices');pts=[vec(q,2,'polygon_uv',0,1) for q in pts];im=Image.new('L',(n,n));ImageDraw.Draw(im).polygon([(a*n-.5,b*n-.5) for a,b in pts],fill=255);mask=np.asarray(im)>0;require(mask.any(),'Empty pool domain')
    obstacles=p.get('obstacles_uv',[]);require(isinstance(obstacles,list) and len(obstacles)<=32,'Expected up to 32 obstacle polygons')
    if obstacles:
        im=Image.new('L',(n,n));draw=ImageDraw.Draw(im)
        for poly in obstacles:
            require(isinstance(poly,list) and 3<=len(poly)<=64,'Obstacle needs 3..64 vertices')
            draw.polygon([(a*n-.5,b*n-.5) for a,b in [vec(q,2,'obstacle UV',0,1) for q in poly]],fill=255)
        mask &= np.asarray(im)==0
        require(mask.any(),'Obstacles block entire pool')
    def weights(uv,radius):
        r2=((x-uv[0])*extent[0])**2+((y-uv[1])*extent[1])**2;w=np.maximum(0,1-r2/radius**2)**2*mask;require(w.sum()>1e-12,'Source/drain outside supported domain or too small for grid');return w/w.sum()
    radius=number(p.get('source_radius_m',min(extent)*.07),'source_radius_m',.001,100);dr=number(p.get('drain_radius_m',radius),'drain_radius_m',.001,100)
    slope=vec(p.get('slope',[0,0]),2,'slope',-1,1)
    config={'extent_m':extent,'source_uv':src,'source_radius_m':radius,'inflow_m3_s':number(p['inflow_m3_s'],'inflow_m3_s',0,100),'inflow_until_s':number(p.get('inflow_until_s',1e6),'inflow_until_s',0,1e6),'drain_m3_s':number(p.get('drain_m3_s',0),'drain_m3_s',0,100),'drain_uv':drain,'drain_radius_m':dr,'capacity_m3':number(p['capacity_m3'],'capacity_m3',.0000001,1e5),'max_depth_m':number(p['max_depth_m'],'max_depth_m',.001,10),'mobility_m2_s':number(p.get('mobility_m2_s',.03),'mobility_m2_s',1e-6,10),'boundary':boundary,'polygon_uv':p.get('polygon_uv'),'slope':slope}
    if 'physical_normals' in p:
        require(type(p['physical_normals']) is bool,'physical_normals must be boolean')
        config['physical_normals']=p['physical_normals']
    bed=(x-.5)*extent[0]*slope[0]+(y-.5)*extent[1]*slope[1]
    if 'bed_m' in p:
        height=np.asarray(p['bed_m'],dtype=float);require(height.shape==(n,n) and np.isfinite(height).all() and np.max(abs(height))<=100,'bed_m must be a finite grid in metres matching size')
        bed+=height;config['bed_m']=height.tolist()
    if obstacles:config['obstacles_uv']=obstacles
    policy=p.get('spill_policy','local');require(policy in ('local','redistribute'),'Unknown spill_policy')
    if 'spill_policy' in p:config['spill_policy']=policy
    area=extent[0]*extent[1]/n**2;require(config['capacity_m3']<=mask.sum()*area*config['max_depth_m']+1e-12,'Capacity exceeds domain maximum depth')
    return config, mask, weights(src,radius),weights(drain,dr), bed,area


def simulate_pool(p,physical,n,frames,duration):
    """Conservative height transport. Pairwise head-gradient diffusion, positivity limiter,
    explicit source/drain/overflow ledger. Art approximation, not Navier-Stokes."""
    integer(n,'pool grid size',2,256);integer(frames,'pool frames',2,64);number(duration,'duration',.01,60)
    c,mask,src,sink,bed,area=pool_config(p,n);dx,dz=np.array(c['extent_m'])/n
    # Mobility is explicit and artist-controlled; viscosity and density are independent.
    # Bounded illustrative reduction for high kinematic viscosity, not a calibrated law.
    nu=physical['viscosity_pa_s']/physical['density_kg_m3'];D=c['mobility_m2_s']/(1+np.sqrt(nu/.0001));interval=duration/(frames-1)
    sub=max(1,math.ceil(interval*D*4/min(dx,dz)**2));require(sub*(frames-1)*n*n<=(18_000_000 if c.get('spill_policy')=='redistribute' else 90_000_000),'Pool work budget exceeded; reduce grid, duration or mobility');dt=interval/sub
    h=np.zeros((n,n));heights=[h.copy()];ledger=[];added=drained=overflow=0.;last_flow=np.zeros((n,n,2));flows=[last_flow.copy()]
    def record(t):return {'time_s':t,'volume_m3':float(h.sum()*area),'injected_m3':added,'drained_m3':drained,'overflow_m3':overflow,'wet_area_m2':float(np.count_nonzero(h>1e-5)*area),'peak_depth_m':float(h.max())}
    ledger.append(record(0.))
    for i in range(frames-1):
        for j in range(sub):
            t=(i*sub+j)*dt;inc=c['inflow_m3_s']*max(0,min(dt,c['inflow_until_s']-t));h+=src*(inc/area);added+=inc
            remove=np.minimum(h,sink*c['drain_m3_s']*dt/area);h-=remove;drained+=float(remove.sum()*area)
            head=h+bed;fx=(head[:,:-1]-head[:,1:])*D*dt/dx**2*(mask[:,:-1]&mask[:,1:]);fz=(head[:-1,:]-head[1:,:])*D*dt/dz**2*(mask[:-1,:]&mask[1:,:])
            out=np.zeros_like(h);out[:,:-1]+=np.maximum(fx,0);out[:,1:]+=np.maximum(-fx,0);out[:-1,:]+=np.maximum(fz,0);out[1:,:]+=np.maximum(-fz,0)
            scale=np.minimum(1,np.divide(h,out,out=np.ones_like(h),where=out>0));fx*=np.where(fx>=0,scale[:,:-1],scale[:,1:]);fz*=np.where(fz>=0,scale[:-1,:],scale[1:,:]);h[:,:-1]-=fx;h[:,1:]+=fx;h[:-1,:]-=fz;h[1:,:]+=fz
            require(h.min()>-1e-10,'Pool transport produced negative depth');h=np.maximum(h,0)
            # Spill exceeding local or total capacity is accounted for, never silently lost.
            if c.get('spill_policy')=='redistribute':
                # Offer surplus to adjacent unblocked cells before recording overflow.
                # Simultaneous donor/receiver limits; no teleportation through walls.
                for _ in range(4):
                    excess=np.maximum(h-c['max_depth_m'],0);room=np.maximum(c['max_depth_m']-h,0)*mask
                    if not excess.any():break
                    transfers=[];demand=np.zeros_like(h);outgoing=np.zeros_like(h)
                    for src_slice,dst_slice in ((np.s_[:,:-1],np.s_[:,1:]),(np.s_[:,1:],np.s_[:,:-1]),(np.s_[:-1,:],np.s_[1:,:]),(np.s_[1:,:],np.s_[:-1,:])):
                        q=np.minimum(excess[src_slice],room[dst_slice])*mask[src_slice]*mask[dst_slice];transfers.append((src_slice,dst_slice,q));demand[dst_slice]+=q;outgoing[src_slice]+=q
                    rs=np.minimum(1,np.divide(room,demand,out=np.ones_like(h),where=demand>0));ds=np.minimum(1,np.divide(excess,outgoing,out=np.ones_like(h),where=outgoing>0))
                    for direction,(a,b,q) in enumerate(transfers):
                        q=q*np.minimum(ds[a],rs[b]);h[a]-=q;h[b]+=q
                        if direction==0:fx+=q
                        elif direction==1:fx-=q
                        elif direction==2:fz+=q
                        else:fz-=q
            spill=np.maximum(h-c['max_depth_m'],0);h-=spill;overflow+=float(spill.sum()*area);vol=float(h.sum()*area)
            if vol>c['capacity_m3']:excess=vol-c['capacity_m3'];h*=c['capacity_m3']/vol;overflow+=excess
            last_flow=np.zeros((n,n,2));last_flow[:,:-1,0]+=fx;last_flow[:,1:,0]+=fx;last_flow[:-1,:,1]+=fz;last_flow[1:,:,1]+=fz;last_flow*=.5;last_flow*=np.array([dx,dz])/dt;last_flow/=np.maximum(h[...,None],1e-5);last_flow[~mask]=0
        heights.append(h.copy());flows.append(last_flow.copy());ledger.append(record((i+1)*interval))
    return c,heights,flows,ledger,{'effective_mobility_m2_s':float(D),'substeps_per_interval':sub,'cell_area_m2':area,'domain_area_m2':float(mask.sum()*area),'model':'conservative height diffusion with static obstacle masks; no inertial waves or runtime collisions'}


def droplets(p,physical,seed,origin,*,period=None):
    fields(p,('count','rate_per_s','radius_m','speed_m_s','direction','spread_deg','lifetime_s','drag','schedule','phase','trajectory_samples'),())
    count=integer(p.get('count',24),'count',1,128);rate=number(p.get('rate_per_s',40),'rate_per_s',.1,10000);radius=number(p.get('radius_m',.015),'radius_m',.0001,1);speed=number(p.get('speed_m_s',physical['speed_m_s']),'speed_m_s',.01,100);direction=np.array(vec(p.get('direction',[0,1,0]),3,'direction',-1,1));require(np.linalg.norm(direction)>1e-8,'Zero droplet direction');direction/=np.linalg.norm(direction);spread=number(p.get('spread_deg',30),'spread_deg',0,85);life=number(p.get('lifetime_s',.7),'lifetime_s',.05,10);drag=number(p.get('drag',.2),'drag',0,20)
    rng=np.random.default_rng(seed);axis=np.eye(3)[np.argmin(abs(direction))];u=np.cross(direction,axis);u/=np.linalg.norm(u);v=np.cross(direction,u);a=rng.uniform(0,2*np.pi,count);q=rng.uniform(np.cos(np.deg2rad(spread)),1,count);dirs=q[:,None]*direction+np.sqrt(1-q*q)[:,None]*(np.cos(a)[:,None]*u+np.sin(a)[:,None]*v);vel=dirs*speed*rng.uniform(.65,1.15,count)[:,None]
    result={'origin_xyz_m':origin,'rate_per_s':rate,'radius_m':radius,'lifetime_s':life,'drag_per_s':drag,'gravity_xyz_m_s2':[0,-physical['gravity_m_s2'],0],'initial_velocities_xyz_m_s':vel.tolist(),'radius_scales':rng.uniform(.5,1.5,count).tolist(),'spawn_phase_s':(np.arange(count)/rate).tolist(),'note':'Deterministic emitter samples; engine must implement spawn, ballistic drag, collision, recycling and blending.'}

    schedule=p.get('schedule','initial_batch')
    require(schedule in ('initial_batch','transport'),'Unknown splash schedule')
    require('phase' not in p or schedule=='transport','phase applies only to transport scheduling')
    if schedule=='transport':
        require(period is not None and life<=period,'Transport splash requires a path and lifetime <= playback period')
        require('rate_per_s' not in p,'Transport splash rate derives from count divided by period')
        phase=number(p.get('phase',0),'splash phase',0,1)
        result.update(schedule=schedule,period_s=period,rate_per_s=count/period,
                      spawn_phase_s=(((np.arange(count)/count+phase)%1)*period).tolist())
    samples=integer(p.get('trajectory_samples',0),'trajectory_samples',0,32)
    require(samples!=1,'Use zero or at least two trajectory samples')
    if samples:
        times=np.linspace(0,life,samples)
        shape=(len(vel),len(times),3)
        motion=_droplet_positions(result,np.broadcast_to(times[None,:],shape[:2]))
        result['trajectories']={'time_since_spawn_s':times.tolist(),'positions_xyz_m':motion.tolist(),
                                'assumptions':'constant gravity and linear drag; no collision or mass coupling'}
    return result


def _droplet_positions(d,age):
    t=np.asarray(age)[...,None]
    v=np.asarray(d['initial_velocities_xyz_m_s'])
    if t.ndim==3:
        v=v[:,None,:]
    g=np.asarray(d['gravity_xyz_m_s2'])
    drag=d['drag_per_s']
    factor=-np.expm1(-drag*t)/drag if drag>1e-5 else t
    g_factor=(t-factor)/drag if drag>1e-5 else .5*t*t
    return np.asarray(d['origin_xyz_m'])+v*factor+g*g_factor
