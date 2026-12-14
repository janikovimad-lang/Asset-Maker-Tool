"""Shared, explicitly controlled design dimensions; no AMT imports."""
import numpy as np
SEED=42
COLORS={'teal':(.045,.28,.29,.25,.35),'steel':(.53,.57,.60,.78,.28),'dark':(.035,.045,.055,.25,.45),'brass':(.66,.34,.10,.72,.32),'red':(.64,.065,.028,.25,.38),'ivory':(.83,.79,.64,.03,.48),'black':(.02,.025,.025,.1,.55)}
# Each adapter provides box, revolve (Y-up), and pipe operations. All dimensions in metres.
def valve(a):
    a.box('base',(1.45,.12,.68),(0,.06,0),'dark',.025)
    for x in [-.42,.42]:
        a.box('foot',(.27,.12,.45),(x,.18,0),'teal',.02)
        for z in [-.16,.16]: a.cyl('anchor',.036,.025,(x,.254,z),'steel',12)
    a.revolve('cast_body',[(0,-.35),(.19,-.35),(.23,-.27),(.29,-.16),(.30,0),(.29,.16),(.23,.27),(.19,.35),(0,.35)],(0,.52,0),'teal',axis='x')
    for sign in [-1,1]:
        x=sign*.41
        a.cyl('neck',.18,.19,(x,.52,0),'teal',48,'x')
        a.revolve('flange',[(0,-.055),(.235,-.055),(.25,-.04),(.25,.04),(.235,.055),(0,.055)],(sign*.56,.52,0),'steel',48,'x')
        a.revolve('port',[(.125,-.04),(.17,-.04),(.17,.04),(.125,.04)],(sign*.63,.52,0),'dark',48,'x')
        for th in np.arange(8)*np.pi/4:
            y=.52+.205*np.cos(th); z=.205*np.sin(th)
            a.cyl('flange_bolt',.026,.13,(sign*.56,y,z),'brass',6,'x')
    a.cyl('bonnet',.19,.095,(0,.81,0),'steel',48)
    a.revolve('stem_housing',[(0,-.10),(.125,-.10),(.14,-.07),(.14,.04),(.095,.10),(0,.10)],(0,.94,0),'teal')
    a.cyl('stem',.045,.16,(0,1.08,0),'steel',32)
    a.cyl('hub',.087,.065,(0,1.18,0),'red',32)
    th=np.linspace(0,2*np.pi,13)[:-1]
    a.revolve('handwheel',[(.23+.026*np.cos(t),.026*np.sin(t)) for t in th],(0,1.18,0),'red',64)
    for angle in np.arange(4)*np.pi/2:
        a.box('spoke',(.19,.035,.038),(.13*np.cos(angle),1.18,.13*np.sin(angle)),'red',.009,angle=-angle)
    a.cyl('hub_nut',.037,.028,(0,1.228,0),'brass',6)
    a.pipe('bypass',[(-.38,.52,.15),(-.38,.52,.37),(.38,.52,.37),(.38,.52,.15)],.035,.006,.09,'brass')
    for x in [-.38,.38]: a.cyl('union',.064,.075,(x,.52,.19),'steel',6,'z')
    a.box('id_plate',(.20,.10,.018),(0,.66,.268),'dark',.006)
    for i,w in enumerate([.115,.09,.13]): a.box('id_mark',(w,.008,.003),(0,.686-i*.022,.279),'ivory',0)

FRACTURE_SITES=np.array([[-.39,-.31,-.23],[-.35,.27,.25],[-.05,.34,-.32],[.36,.27,.22],[.35,-.32,.30],[.13,-.30,-.31],[-.04,.04,.05],[.31,.04,-.22],[-.30,-.06,.32]])
OUTSIDE=(.055,.27,.32,.1,.5); INSIDE=(.52,.40,.25,0,.85)
N=512; TILE=.40
AUDIO_CASES=[('steel_on_steel','steel','steel'),('steel_on_concrete','steel','concrete'),('steel_on_wood','steel','wood')]
