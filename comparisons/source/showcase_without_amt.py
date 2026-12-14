"""Independent NumPy/trimesh build of the same three flagship designs."""
from pathlib import Path
import itertools, sys
import numpy as np
import trimesh as tm
from scipy.interpolate import PchipInterpolator
from showcase_design import PALETTE as C


def material(color,metal=0,rough=.55):
    return tm.visual.material.PBRMaterial(name=color,baseColorFactor=C[color],metallicFactor=metal,roughnessFactor=rough)


M={"steel":material("steel",.86,.22),"dark":material("dark_steel",.78,.3),"gold":material("gold",.82,.25),
   "leather":material("leather",0,.72),"cloth":material("cloth",0,.86),"wood":material("wood",0,.6),
   "wood_light":material("wood_light",0,.58),"velvet":material("velvet",0,.9),"cat":material("cat",0,.93),
   "cat_light":material("cat_light",0,.96),"cat_dark":material("cat_dark",0,.98),"eye":material("eye",0,.18),"black":material("black",.05,.72)}


def add(scene,name,mesh,material,pos=(0,0,0)):
    mesh=mesh.copy();mesh.visual=tm.visual.TextureVisuals(material=M[material]);t=np.eye(4);t[:3,3]=pos;scene.add_geometry(mesh,geom_name=name,node_name=name,transform=t)


def align_y(vector):
    vector=np.asarray(vector,float);return tm.geometry.align_vectors([0,1,0],vector/np.linalg.norm(vector))


def rounded_box(size,r):
    offsets=tm.creation.icosphere(subdivisions=2,radius=r).vertices
    corners=np.array(list(itertools.product([-1,1],repeat=3)))*(np.asarray(size)/2-r)
    return tm.convex.convex_hull((corners[:,None]+offsets).reshape(-1,3))


def box(size,r=0,segments=3): return rounded_box(size,r) if r else tm.creation.box(size)


def cylinder(radius,height,segments=32):
    m=tm.creation.cylinder(radius=radius,height=height,sections=segments);m.apply_transform(tm.geometry.align_vectors([0,0,1],[0,1,0]));return m


def cone(radius,height,segments=24):
    m=tm.creation.cone(radius=radius,height=height,sections=segments);m.apply_translation([0,0,-height/2]);m.apply_transform(tm.geometry.align_vectors([0,0,1],[0,1,0]));return m


def ellipsoid(size,segments=32):
    m=tm.creation.icosphere(subdivisions=3,radius=1);m.apply_scale(np.asarray(size)/2);return m


def ring(radius,tube,segments=32):
    m=tm.creation.torus(major_radius=radius,minor_radius=radius*.01+tube,major_sections=segments,minor_sections=8)
    m.apply_transform(tm.geometry.align_vectors([0,0,1],[0,1,0]));return m


def rotate(mesh,deg):
    r=tm.transformations.euler_matrix(*np.radians(deg),axes="sxyz");mesh=mesh.copy();mesh.apply_transform(r);return mesh


def lathe(profile,segments=32):
    # trimesh revolves around Z; remap to the Y-up convention used by the showcase.
    m=tm.creation.revolve(np.asarray(profile),sections=segments);m.apply_transform(tm.geometry.align_vectors([0,0,1],[0,1,0]));return m


def limb(a,b,r,segments=20):
    a=np.asarray(a,float);b=np.asarray(b,float);m=cylinder(r,np.linalg.norm(b-a),segments);m.apply_transform(align_y(b-a));return m,(a+b)/2


def segmented_curve(points,radii,sides=16,subdivisions=4):
    """Independent straight-span sweep with interpolated rings and local frames."""
    points=np.asarray(points,float);length=np.linalg.norm(np.diff(points,axis=0),axis=1);knots=np.r_[0,np.cumsum(length)];knots/=knots[-1]
    t=np.concatenate([np.linspace(a,b,subdivisions,endpoint=False) for a,b in zip(knots[:-1],knots[1:])]+[np.array([1.])])
    centers=np.column_stack([np.interp(t,knots,points[:,i]) for i in range(3)]);radius=PchipInterpolator(np.linspace(0,1,len(radii)),radii)(t)
    tangent=np.gradient(centers,axis=0);tangent/=np.linalg.norm(tangent,axis=1)[:,None];axis=np.tile([1.,0,0],(len(t),1));axis[np.abs(tangent[:,0])>.9]=[0,0,1]
    u=axis-(axis*tangent).sum(1)[:,None]*tangent;u/=np.linalg.norm(u,axis=1)[:,None];v=np.cross(tangent,u);angle=np.arange(sides)*2*np.pi/sides
    rings=centers[:,None]+radius[:,None,None]*(np.cos(angle)[None,:,None]*u[:,None]+np.sin(angle)[None,:,None]*v[:,None]);vertices=rings.reshape(-1,3);faces=[]
    for i in range(len(t)-1):
        for j in range(sides):
            a=i*sides+j;b=i*sides+(j+1)%sides;c=a+sides;d=b+sides;faces.extend(((a,b,c),(b,d,c)))
    m=tm.Trimesh(vertices,faces,process=True);m.fix_normals();return tm.graph.smooth_shade(m,angle=np.radians(42),facet_minarea=None)


def export(scene,path): path.write_bytes(tm.exchange.gltf.export_glb(scene,include_normals=True))


def knight(path):
    s=tm.Scene();add(s,"display_plinth",cylinder(.6,.11,48),"dark",(0,.055,0))
    for side in (-1,1):
        x=.18*side;add(s,f"boot_{side}",ellipsoid((.25,.18,.46)),"dark",(x,.18,.09));add(s,f"greave_{side}",ellipsoid((.19,.55,.18)),"steel",(x,.54,0));add(s,f"knee_{side}",ellipsoid((.25,.20,.22)),"gold",(x,.81,-.01))
        add(s,f"knee_spike_{side}",rotate(cone(.06,.22,16),(0,0,90*side)),"steel",(x+.16*side,.81,-.01));add(s,f"cuiss_{side}",ellipsoid((.24,.52,.22)),"steel",(x,1.08,0))
        for i in range(3):add(s,f"thigh_lame_{side}_{i}",ring(.12+i*.006,.014,24),"gold",(x,.91+i*.085,0))
    add(s,"mail_skirt",lathe([(0,-.3),(.30,-.3),(.38,.24),(.29,.34),(0,.34)]),"dark",(0,1.22,0))
    for i in range(8):
        a=i*2*np.pi/8;add(s,f"tasset_{i}",rotate(box((.14,.36,.055),.025),(8*np.sin(a),0,-np.degrees(a))),"steel",(.31*np.sin(a),1.25,.18*np.cos(a)))
    add(s,"breastplate",ellipsoid((.74,.72,.36)),"steel",(0,1.57,-.01));add(s,"chest_ridge",rotate(cone(.08,.58,20),(90,0,0)),"gold",(0,1.58,-.23));add(s,"gorget",ring(.22,.04,36),"gold",(0,1.88,0))
    for side in (-1,1):
        add(s,f"pauldron_{side}",ellipsoid((.42,.24,.46)),"steel",(.46*side,1.78,0))
        for j in range(3):add(s,f"pauldron_lame_{side}_{j}",rotate(box((.32,.08,.28),.025),(0,0,8*side)),"gold",(.50*side,1.65-j*.07,.01))
        upper,elbow,hand=(.52*side,1.54,0),(.62*side,1.27,.03),(.69*side,1.01,.01)
        for n,a,b,r in (("upper",upper,elbow,.105),("fore",elbow,hand,.085)):
            mesh,pos=limb(a,b,r);add(s,f"{n}_arm_{side}",mesh,"steel",pos)
        add(s,f"elbow_{side}",ellipsoid((.23,.19,.23)),"gold",elbow);add(s,f"elbow_spike_{side}",rotate(cone(.045,.18,14),(0,0,90*side)),"steel",(elbow[0]+.13*side,elbow[1],elbow[2]));add(s,f"gauntlet_{side}",ellipsoid((.18,.24,.16)),"dark",hand)
        for j in range(4):add(s,f"finger_{side}_{j}",box((.025,.13,.025),.008),"steel",(hand[0]+(j-1.5)*.032,hand[1]-.12,hand[2]-.02))
    add(s,"helmet",ellipsoid((.44,.48,.42)),"steel",(0,2.12,0));add(s,"visor",box((.38,.16,.07),.035),"dark",(0,2.12,-.205))
    for i in range(5):add(s,f"visor_slit_{i}",box((.035,.035,.025),.006),"black",((i-2)*.07,2.13,-.245))
    add(s,"helmet_crown",ring(.225,.026,36),"gold",(0,2.23,0));add(s,"helmet_fin",box((.055,.27,.39),.015),"gold",(0,2.32,.03));add(s,"horsehair_plume",segmented_curve([[0,2.48,.02],[0,2.7,0],[.08,2.82,.05],[.21,2.75,.11]],[.075,.095,.07,.012]),"cloth")
    add(s,"shield",rotate(ellipsoid((.72,.92,.11)),(0,0,-8)),"cloth",(-.72,1.26,-.04));add(s,"shield_boss",ellipsoid((.24,.24,.16)),"gold",(-.76,1.31,-.13))
    for a in range(0,360,45):add(s,f"shield_rivet_{a}",ellipsoid((.045,.045,.025)),"gold",(-.76+.27*np.sin(np.radians(a)),1.31+.35*np.cos(np.radians(a)),-.12))
    blade,pos=limb((.72,.72,.02),(.78,2.08,.04),.035,16);add(s,"sword_blade",blade,"steel",pos);add(s,"sword_guard",box((.42,.055,.07),.015),"gold",(.72,.86,.02));add(s,"sword_grip",cylinder(.045,.24,16),"leather",(.72,.7,.02));export(s,path)


def throne(path):
    s=tm.Scene();add(s,"plinth",box((1.42,.12,1.18),.07),"dark",(0,.06,0));add(s,"seat_frame",box((1.05,.20,.82),.07),"wood",(0,.72,0));add(s,"seat_cushion",box((.93,.19,.70),.09),"velvet",(0,.86,-.02));add(s,"back_panel",box((.93,1.38,.16),.055),"wood",(0,1.55,.30));add(s,"back_velvet",box((.73,1.03,.10),.07),"velvet",(0,1.58,.20))
    post=[(0,-.78),(.10,-.78),(.075,-.45),(.12,-.30),(.075,.35),(.13,.56),(.06,.72),(0,.78)];leg=[(0,-.42),(.11,-.42),(.085,-.28),(.13,-.18),(.075,0),(.11,.18),(.085,.42),(0,.42)]
    for side in (-1,1):
        x=.53*side;add(s,f"front_leg_{side}",lathe(leg,28),"wood_light",(x,.42,-.28));add(s,f"rear_leg_{side}",box((.15,.84,.16),.045),"wood",(x,.42,.29));add(s,f"post_{side}",lathe(post,28),"wood_light",(x,1.58,.30));add(s,f"finial_{side}",cone(.13,.35),"gold",(x,2.52,.30));add(s,f"arm_{side}",box((.18,.16,.85),.07),"wood",(x,1.08,-.03));add(s,f"arm_pad_{side}",box((.16,.11,.68),.05),"velvet",(x,1.19,-.08))
        for i in range(4):add(s,f"arm_rosette_{side}_{i}",ellipsoid((.07,.07,.035)),"gold",(x,1.07,-.32+i*.18))
    add(s,"crest",lathe([(0,-.13),(.36,-.13),(.46,0),(.30,.12),(0,.12)],36),"gold",(0,2.34,.25))
    for side in (-1,1):add(s,f"gothic_arch_{side}",segmented_curve([[0,1.18,.16],[.27*side,1.55,.13],[.28*side,1.96,.14],[0,2.21,.16]],[.028]*4,10),"gold")
    for y in (1.11,2.12):add(s,f"back_trim_{y}",box((.87,.045,.06),.015),"gold",(0,y,.16))
    for x in (-.24,0,.24):
        for y in (1.35,1.62,1.89):add(s,f"tuft_{x}_{y}",ellipsoid((.055,.055,.035)),"gold",(x,y,.135))
    for y,z in ((.35,.31),(.28,-.29)):add(s,f"stretcher_{y}_{z}",box((1,.07,.07),.02),"wood_light",(0,y,z))
    for side in (-1,1):
        rail,pos=limb((-.50,.35,side*.30),(.50,.35,side*.30),.035,16);add(s,f"side_rail_{side}",rail,"wood_light",pos)
    export(s,path)


def cat(path):
    s=tm.Scene();add(s,"plinth",cylinder(.72,.09,48),"dark",(0,.045,0));add(s,"torso",rotate(ellipsoid((.63,1.04,.55)),(0,0,-8)),"cat",(0,.80,.05));add(s,"chest",ellipsoid((.55,.68,.52)),"cat_light",(0,1.16,-.02));add(s,"head",ellipsoid((.61,.56,.58)),"cat",(0,1.57,-.04));add(s,"muzzle_left",ellipsoid((.25,.18,.18)),"cat_light",(-.105,1.49,-.31));add(s,"muzzle_right",ellipsoid((.25,.18,.18)),"cat_light",(.105,1.49,-.31))
    for side in (-1,1):
        add(s,f"ear_{side}",rotate(cone(.19,.42),(0,0,-18*side)),"cat",(.20*side,1.91,-.01));add(s,f"inner_ear_{side}",rotate(cone(.10,.29),(0,0,-18*side)),"leather",(.20*side,1.90,-.16));add(s,f"eye_socket_{side}",ellipsoid((.19,.13,.07)),"cat_light",(.145*side,1.64,-.305));add(s,f"eye_{side}",ellipsoid((.115,.09,.045)),"eye",(.145*side,1.64,-.345));add(s,f"pupil_{side}",ellipsoid((.026,.072,.022)),"black",(.145*side,1.64,-.375));add(s,f"front_leg_{side}",ellipsoid((.18,.68,.18)),"cat",(.20*side,.54,-.27));add(s,f"front_paw_{side}",ellipsoid((.23,.15,.34)),"cat_light",(.20*side,.18,-.34));add(s,f"haunch_{side}",ellipsoid((.40,.53,.42)),"cat",(.30*side,.58,.21));add(s,f"rear_paw_{side}",ellipsoid((.32,.17,.46)),"cat_light",(.31*side,.16,-.02))
    add(s,"nose",rotate(cone(.085,.09),(90,0,0)),"cat_dark",(0,1.52,-.43));add(s,"chin",ellipsoid((.21,.12,.12)),"cat_light",(0,1.39,-.34));add(s,"tail",segmented_curve([[.28,.61,.28],[.56,.74,.38],[.65,1.10,.28],[.55,1.45,.17],[.36,1.62,.08]],[.115,.10,.08,.055,.018],16,5),"cat")
    for side in (-1,1):
        for i in range(4):
            start=np.array([.12*side,1.50-i*.026,-.40]);end=np.array([(.48+i*.035)*side,1.53-i*.055,-.48]);mesh,pos=limb(start,end,.008,8);add(s,f"whisker_{side}_{i}",mesh,"cat_light",pos)
        add(s,f"brow_{side}",segmented_curve([[.06*side,1.72,-.34],[.15*side,1.76,-.35],[.23*side,1.72,-.33]],[.012,.018,.006],8,3),"cat_dark")
        for i in range(3):add(s,f"toe_{side}_{i}",box((.025,.035,.10),.009),"cat_dark",((.20+(i-1)*.055)*side,.16,-.49))
    for i,(y,width) in enumerate(((1.38,.28),(1.22,.36),(.98,.43),(.75,.46))):add(s,f"torso_stripe_{i}",box((width,.028,.045),.009),"cat_dark",(0,y,-.30+i*.025))
    for side in (-1,1):
        for i in range(3):add(s,f"cheek_stripe_{side}_{i}",rotate(box((.16-.025*i,.022,.035),.006),(0,0,(-18-i*10)*side)),"cat_dark",(.25*side,1.53-i*.07,-.31))
    export(s,path)


if __name__=="__main__":
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True);knight(out/"knight.glb");throne(out/"throne.glb");cat(out/"cat.glb")
