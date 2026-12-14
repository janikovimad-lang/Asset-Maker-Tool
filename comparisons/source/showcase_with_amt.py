"""Build the flagship models from AMT primitives, curves and the compact GLB writer."""
from pathlib import Path
import sys
import numpy as np
from amt.geometry import Mesh, box, cylinder, lathe, rotation_xyz
from amt.organic_geometry import Curve, Profile, sweep
from amt.glb import Writer
from amt.glb_optimize import optimize
from showcase_design import PALETTE as C


def mat(color, metal=0.0, rough=.55):
    return {"color": C[color], "metallic": metal, "roughness": rough, "name": color}


M = {"steel": mat("steel", .86, .22), "dark": mat("dark_steel", .78, .3),
     "gold": mat("gold", .82, .25), "leather": mat("leather", 0, .72),
     "cloth": mat("cloth", 0, .86), "wood": mat("wood", 0, .6),
     "wood_light": mat("wood_light", 0, .58), "velvet": mat("velvet", 0, .9),
     "cat": mat("cat", 0, .93), "cat_light": mat("cat_light", 0, .96),
     "cat_dark": mat("cat_dark", 0, .98), "eye": mat("eye", 0, .18),
     "black": mat("black", .05, .72)}


def scaled(mesh, scale):
    s=np.asarray(scale,float); p=mesh.positions*s; n=mesh.normals/s; n/=np.linalg.norm(n,axis=1)[:,None]
    return Mesh(p,n,mesh.uv.copy(),mesh.triangles.copy()).validate()


def rotated(mesh, deg): return mesh.rotated(rotation_xyz(deg))


def ellipsoid(size, segments=32):
    x,y,z=np.asarray(size)/2
    angle=np.linspace(-np.pi/2,np.pi/2,11);profile=[(x*np.cos(t),y*np.sin(t)) for t in angle];profile[0]=(0,-y);profile[-1]=(0,y)
    return scaled(lathe(profile,min(segments,24)),(1,1,z/x))


def cone(radius,height,segments=24): return lathe([(0,-height/2),(radius,-height/2),(radius*.72,-height*.35),(0,height/2)],segments)


def ring(radius,tube,segments=32):
    a=np.linspace(0,2*np.pi,9)[:-1]; return lathe([(radius+tube*np.cos(t),tube*np.sin(t)) for t in a],segments)


def limb(a,b,r,segments=20):
    a=np.asarray(a,float);b=np.asarray(b,float);v=b-a;h=np.linalg.norm(v);up=v/h
    axis=np.array([1.,0,0]) if abs(up[1])>.9 else np.array([0.,1,0]);x=np.cross(axis,up);x/=np.linalg.norm(x);z=np.cross(x,up)
    return cylinder(r,h,segments).rotated(np.column_stack([x,up,z])),(a+b)/2


def curve_mesh(points,radii,steps=22,sides=14):
    return sweep(Curve(points,[1,0,0]),Profile([[float(t),r,r] for t,r in zip(np.linspace(0,1,len(radii)),radii)],2,"radius"),steps,sides)


def add(w,name,mesh,material,pos=(0,0,0)): w.add(name,mesh,M[material],pos)


def export(w,path):
    for mesh in w.doc["meshes"]:
        for primitive in mesh["primitives"]: primitive["attributes"].pop("TEXCOORD_0",None)
    raw=path.with_suffix(".raw.glb");w.write(raw);optimize(raw,path);raw.unlink()


def knight(path):
    w=Writer(); add(w,"display_plinth",cylinder(.6,.11,48),"dark",(0,.055,0))
    # Boots, greaves, poleyns and articulated thigh armour.
    for side in (-1,1):
        x=.18*side
        add(w,f"boot_{side}",rotated(ellipsoid((.25,.18,.46),24),(0,0,0)),"dark",(x,.18,.09))
        add(w,f"greave_{side}",ellipsoid((.19,.55,.18),28),"steel",(x,.54,0))
        add(w,f"knee_{side}",ellipsoid((.25,.20,.22),24),"gold",(x,.81,-.01))
        add(w,f"knee_spike_{side}",rotated(cone(.06,.22,16),(0,0,90*side)),"steel",(x+.16*side,.81,-.01))
        add(w,f"cuiss_{side}",ellipsoid((.24,.52,.22),28),"steel",(x,1.08,0))
        for i in range(3): add(w,f"thigh_lame_{side}_{i}",ring(.12+i*.006,.014,24),"gold",(x,.91+i*.085,0))
    add(w,"mail_skirt",lathe([(0,-.3),(.30,-.3),(.38,.24),(.29,.34),(0,.34)],32),"dark",(0,1.22,0))
    for i in range(8):
        a=i*2*np.pi/8; add(w,f"tasset_{i}",rotated(box((.14,.36,.055),.025,3),(8*np.sin(a),0,-np.degrees(a))),"steel",(.31*np.sin(a),1.25,.18*np.cos(a)))
    # Breastplate, backplate, gorget, pauldrons and layered arm protection.
    add(w,"breastplate",ellipsoid((.74,.72,.36),40),"steel",(0,1.57,-.01));add(w,"chest_ridge",rotated(cone(.08,.58,20),(90,0,0)),"gold",(0,1.58,-.23))
    add(w,"gorget",ring(.22,.04,36),"gold",(0,1.88,0))
    for side in (-1,1):
        add(w,f"pauldron_{side}",ellipsoid((.42,.24,.46),30),"steel",(.46*side,1.78,0))
        for j in range(3): add(w,f"pauldron_lame_{side}_{j}",rotated(box((.32,.08,.28),.025,3),(0,0,8*side)),"gold",(.50*side,1.65-j*.07,.01))
        upper,elbow,hand=(.52*side,1.54,0),(.62*side,1.27,.03),(.69*side,1.01,.01)
        for n,a,b,r in (("upper",upper,elbow,.105),("fore",elbow,hand,.085)):
            mesh,pos=limb(a,b,r);add(w,f"{n}_arm_{side}",mesh,"steel",pos)
        add(w,f"elbow_{side}",ellipsoid((.23,.19,.23),24),"gold",elbow)
        add(w,f"elbow_spike_{side}",rotated(cone(.045,.18,14),(0,0,90*side)),"steel",(elbow[0]+.13*side,elbow[1],elbow[2]))
        add(w,f"gauntlet_{side}",ellipsoid((.18,.24,.16),24),"dark",hand)
        for j in range(4): add(w,f"finger_{side}_{j}",box((.025,.13,.025),.008,2),"steel",(hand[0]+(j-1.5)*.032,hand[1]-.12,hand[2]-.02))
    # Helmet with visor slits, crown band, plume and a shield/sword silhouette.
    add(w,"helmet",ellipsoid((.44,.48,.42),36),"steel",(0,2.12,0));add(w,"visor",box((.38,.16,.07),.03,3),"dark",(0,2.12,-.205))
    for i in range(5): add(w,f"visor_slit_{i}",box((.035,.035,.025),.006,2),"black",((i-2)*.07,2.13,-.245))
    add(w,"helmet_crown",ring(.225,.026,36),"gold",(0,2.23,0));add(w,"helmet_fin",box((.055,.27,.39),.015,2),"gold",(0,2.32,.03))
    plume=curve_mesh([[0,2.48,.02],[0,2.7,.0],[.08,2.82,.05],[.21,2.75,.11]], [.075,.095,.07,.012],24,14);add(w,"horsehair_plume",plume,"cloth")
    add(w,"shield",rotated(ellipsoid((.72,.92,.11),32),(0,0,-8)),"cloth",(-.72,1.26,-.04));add(w,"shield_boss",ellipsoid((.24,.24,.16),24),"gold",(-.76,1.31,-.13))
    for a in range(0,360,45): add(w,f"shield_rivet_{a}",ellipsoid((.045,.045,.025),12),"gold",(-.76+.27*np.sin(np.radians(a)),1.31+.35*np.cos(np.radians(a)),-.12))
    blade,pos=limb((.72,.72,.02),(.78,2.08,.04),.035,16);add(w,"sword_blade",blade,"steel",pos);add(w,"sword_guard",box((.42,.055,.07),.015,2),"gold",(.72,.86,.02));add(w,"sword_grip",cylinder(.045,.24,16),"leather",(.72,.7,.02))
    export(w,path)


def throne(path):
    w=Writer();add(w,"plinth",box((1.42,.12,1.18),.05,4),"dark",(0,.06,0))
    add(w,"seat_frame",box((1.05,.20,.82),.07,4),"wood",(0,.72,0));add(w,"seat_cushion",box((.93,.19,.70),.09,5),"velvet",(0,.86,-.02))
    add(w,"back_panel",box((.93,1.38,.16),.055,4),"wood",(0,1.55,.30));add(w,"back_velvet",box((.73,1.03,.10),.045,4),"velvet",(0,1.58,.20))
    for side in (-1,1):
        x=.53*side
        add(w,f"front_leg_{side}",lathe([(0,-.42),(.11,-.42),(.085,-.28),(.13,-.18),(.075,.0),(.11,.18),(.085,.42),(0,.42)],28),"wood_light",(x,.42,-.28))
        add(w,f"rear_leg_{side}",box((.15,.84,.16),.045,4),"wood",(x,.42,.29))
        add(w,f"post_{side}",lathe([(0,-.78),(.10,-.78),(.075,-.45),(.12,-.30),(.075,.35),(.13,.56),(.06,.72),(0,.78)],28),"wood_light",(x,1.58,.30))
        add(w,f"finial_{side}",cone(.13,.35,24),"gold",(x,2.52,.30))
        add(w,f"arm_{side}",box((.18,.16,.85),.07,4),"wood",(x,1.08,-.03));add(w,f"arm_pad_{side}",box((.16,.11,.68),.05,4),"velvet",(x,1.19,-.08))
        for i in range(4): add(w,f"arm_rosette_{side}_{i}",ellipsoid((.07,.07,.035),14),"gold",(x,1.07,-.32+i*.18))
    # Carved crest, gothic arches, trim, buttons and stretcher joinery.
    add(w,"crest",lathe([(0,-.13),(.36,-.13),(.46,0),(.30,.12),(0,.12)],36),"gold",(0,2.34,.25))
    for side in (-1,1):
        arch=curve_mesh([[0,1.18,.16],[.27*side,1.55,.13],[.28*side,1.96,.14],[0,2.21,.16]],[.028]*4,22,10);add(w,f"gothic_arch_{side}",arch,"gold")
    for y in (1.11,2.12): add(w,f"back_trim_{y}",box((.87,.045,.06),.015,2),"gold",(0,y,.16))
    for x in (-.24,0,.24):
        for y in (1.35,1.62,1.89): add(w,f"tuft_{x}_{y}",ellipsoid((.055,.055,.035),14),"gold",(x,y,.135))
    for y,z in ((.35,.31),(.28,-.29)):
        add(w,f"stretcher_{y}_{z}",box((1.0,.07,.07),.02,2),"wood_light",(0,y,z))
    for side in (-1,1):
        rail,pos=limb((-.50,.35,side*.30),(.50,.35,side*.30),.035,16);add(w,f"side_rail_{side}",rail,"wood_light",pos)
    export(w,path)


def cat(path):
    w=Writer();add(w,"plinth",cylinder(.72,.09,48),"dark",(0,.045,0))
    add(w,"torso",rotated(ellipsoid((.63,1.04,.55),40),(0,0,-8)),"cat",(0,.80,.05));add(w,"chest",ellipsoid((.55,.68,.52),36),"cat_light",(0,1.16,-.02))
    add(w,"head",ellipsoid((.61,.56,.58),40),"cat",(0,1.57,-.04));add(w,"muzzle_left",ellipsoid((.25,.18,.18),24),"cat_light",(-.105,1.49,-.31));add(w,"muzzle_right",ellipsoid((.25,.18,.18),24),"cat_light",(.105,1.49,-.31))
    for side in (-1,1):
        add(w,f"ear_{side}",rotated(cone(.19,.42,24),(0,0,-18*side)),"cat",(.20*side,1.91,-.01))
        add(w,f"inner_ear_{side}",rotated(cone(.10,.29,20),(0,0,-18*side)),"leather",(.20*side,1.90,-.16))
        add(w,f"eye_socket_{side}",ellipsoid((.19,.13,.07),24),"cat_light",(.145*side,1.64,-.305));add(w,f"eye_{side}",ellipsoid((.115,.09,.045),24),"eye",(.145*side,1.64,-.345));add(w,f"pupil_{side}",ellipsoid((.026,.072,.022),16),"black",(.145*side,1.64,-.375))
        add(w,f"front_leg_{side}",ellipsoid((.18,.68,.18),28),"cat",(.20*side,.54,-.27));add(w,f"front_paw_{side}",ellipsoid((.23,.15,.34),24),"cat_light",(.20*side,.18,-.34))
        add(w,f"haunch_{side}",ellipsoid((.40,.53,.42),30),"cat",(.30*side,.58,.21));add(w,f"rear_paw_{side}",ellipsoid((.32,.17,.46),26),"cat_light",(.31*side,.16,-.02))
    add(w,"nose",rotated(cone(.085,.09,20),(90,0,0)),"cat_dark",(0,1.52,-.43));add(w,"chin",ellipsoid((.21,.12,.12),20),"cat_light",(0,1.39,-.34))
    # Smooth AMT tail, eyebrows, whiskers, toes and layered tabby markings.
    tail=curve_mesh([[.28,.61,.28],[.56,.74,.38],[.65,1.10,.28],[.55,1.45,.17],[.36,1.62,.08]],[.115,.10,.08,.055,.018],34,16);add(w,"tail",tail,"cat")
    for side in (-1,1):
        for i in range(4):
            start=np.array([.12*side,1.50-i*.026,-.40]);end=np.array([(.48+i*.035)*side,1.53-i*.055,-.48]);mesh,pos=limb(start,end,.008,8);add(w,f"whisker_{side}_{i}",mesh,"cat_light",pos)
        brow=curve_mesh([[.06*side,1.72,-.34],[.15*side,1.76,-.35],[.23*side,1.72,-.33]],[.012,.018,.006],10,8);add(w,f"brow_{side}",brow,"cat_dark")
        for i in range(3): add(w,f"toe_{side}_{i}",box((.025,.035,.10),.009,2),"cat_dark",((.20+(i-1)*.055)*side,.16,-.49))
    for i,(y,width) in enumerate(((1.38,.28),(1.22,.36),(.98,.43),(.75,.46))): add(w,f"torso_stripe_{i}",box((width,.028,.045),.009,2),"cat_dark",(0,y,-.30+i*.025))
    for side in (-1,1):
        for i in range(3): add(w,f"cheek_stripe_{side}_{i}",rotated(box((.16-.025*i,.022,.035),.006,2),(0,0,(-18-i*10)*side)),"cat_dark",(.25*side,1.53-i*.07,-.31))
    export(w,path)


if __name__ == "__main__":
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
    knight(out/"knight.glb");throne(out/"throne.glb");cat(out/"cat.glb")
