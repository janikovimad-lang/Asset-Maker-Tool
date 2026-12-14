"""Stylized mechanical character design with angular armor and named mounting sockets."""
import numpy as np
from .common import Recipe, fields, number
from .geometry import box,cylinder,rotation_xyz
from .mesh_tools import prism
from .model_output import publish_parts

ARMOR={'name':'armor','color':[.20,.31,.36,1],'metallic':.58,'roughness':.36}
JOINT={'name':'joint','color':[.045,.055,.06,1],'metallic':.4,'roughness':.55}
TRIM={'name':'trim','color':[.72,.34,.06,1],'metallic':.35,'roughness':.45}
LENS={'name':'lens','color':[.09,.55,.72,1],'metallic':.25,'roughness':.19}

def robot(ctx,p):
    fields(p,('height','armor','joint','trim','lens','origin'))
    h=number(p.get('height',1.8),'height',.4,4); parts=[];sockets={};armor=p.get('armor',ARMOR);joint=p.get('joint',JOINT);trim=p.get('trim',TRIM);lens=p.get('lens',LENS)
    def panel(name,poly,depth,at,mat):
        # XZ profile becomes XY front silhouette by rotating about X.
        pts=np.asarray(poly)*h; mesh=prism(pts,depth*h).rotated(rotation_xyz([-90,0,0]));parts.append((name,mesh,mat,np.asarray(at)*h))
    def b(name,size,at,mat,bevel=.008):parts.append((name,box((np.asarray(size)*h).tolist(),bevel*h,2),mat,np.asarray(at)*h))
    def axle(name,r,length,at,axis='x'):
        mesh=cylinder(r*h,length*h,20).rotated(rotation_xyz([0,0,90] if axis=='x' else [90,0,0]));parts.append((name,mesh,joint,np.asarray(at)*h))
    panel('torso',[[-.105,-.12],[.105,-.12],[.17,.085],[.11,.14],[-.11,.14],[-.17,.085]],.14,[0,.70,0],armor)
    b('chest_plate',[.19,.10,.045],[0,.735,.078],trim);b('chest_inset',[.13,.052,.022],[0,.74,.104],joint,.004)
    for j in range(3):b(f'breather_{j}',[.09,.006,.014],[0,.725+j*.013,.119],lens,.001)
    b('backpack',[.21,.17,.07],[0,.715,-.105],joint);b('hip',[.19,.09,.13],[0,.50,0],armor)
    b('neck',[.07,.06,.07],[0,.84,0],joint,.005)
    panel('head',[[-.09,-.055],[.09,-.055],[.10,.04],[.06,.08],[-.06,.08],[-.10,.04]],.12,[0,.91,0],armor)
    b('visor',[.16,.042,.026],[0,.92,.065],joint,.006);b('optics',[.115,.018,.014],[0,.92,.081],lens,.003)
    for sign,label in [(-1,'left'),(1,'right')]:
        x=sign*.115; sx=sign*.206
        axle(label+'_hip',.042,.055,[x,.47,0]);panel(label+'_thigh',[[-.043,-.092],[.043,-.092],[.056,.095],[-.056,.095]],.085,[x,.365,0],armor)
        axle(label+'_knee',.039,.105,[x,.255,0]);b(label+'_knee_plate',[.075,.068,.035],[x,.25,.055],trim)
        panel(label+'_shin',[[-.048,-.10],[.048,-.10],[.058,.09],[-.058,.09]],.095,[x,.135,0],armor)
        b(label+'_foot',[.11,.055,.19],[x,.028,.034],joint);b(label+'_toe',[.102,.045,.095],[x,.045,.085],armor)
        axle(label+'_shoulder',.046,.075,[sx,.775,0]);b(label+'_shoulder_armor',[.115,.10,.125],[sx,.80,0],armor)
        panel(label+'_upper_arm',[[-.037,-.064],[.037,-.064],[.045,.064],[-.045,.064]],.075,[sx,.68,0],armor)
        axle(label+'_elbow',.03,.08,[sx,.60,0]);panel(label+'_forearm',[[-.04,-.069],[.04,-.069],[.05,.069],[-.05,.069]],.085,[sx,.52,0],armor)
        b(label+'_palm',[.065,.055,.064],[sx,.423,0],joint,.005)
        for j in range(3):b(f'{label}_finger_{j}',[.016,.046,.023],[sx+(j-1)*.021,.39,.025],armor,.003)
        sockets.update({label+'_shoulder':[sx*h,.775*h,0],label+'_elbow':[sx*h,.60*h,0],label+'_wrist':[sx*h,.45*h,0],label+'_hip':[x*h,.47*h,0],label+'_knee':[x*h,.255*h,0],label+'_ankle':[x*h,.06*h,0]})
    sockets.update({'neck':[0,.84*h,0],'head_top':[0,.99*h,0]})
    return publish_parts(ctx,p,[parts],sockets,{'style':'stylized_service_robot','limitations':['Static modular character with named parts and mounting points, not a rig or animation. Panel geometry is intentionally stylized.']})
RECIPES=[Recipe('character.robot','Static angular service robot with named armor parts, optics and joint sockets.',{'height':'nominal metres','armor':'material','joint':'material','trim':'material','lens':'material','origin':'ground/center/authored'},robot)]
