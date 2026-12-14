"""Shared design brief and dimensions for both authoring paths (metres)."""
import numpy as np

# Branching sculptural coral: trunk and seven tapered, curved arms.
# Path stations are shared, radii are at normalized path parameters.
CORAL=[('trunk', [[0,0,0],[.025,.28,0],[-.045,.56,.035],[.015,.87,.01],[.04,1.10,-.025]], [.115,.105,.083,.061,.022])]
for i in range(7):
    a=i*2.399963; y=.20+i*.105; reach=.43-.021*i
    d=np.array([np.cos(a),0,np.sin(a)]); side=np.array([-d[2],0,d[0]])
    base=np.array([0,y,0]); path=[base,base+d*.12+[0,.07,0],base+d*(reach*.64)+side*.055+[0,.20,0],base+d*reach+side*.085+[0,.38,0],base+d*(reach*.94)+side*.12+[0,.52,0]]
    r=.067-i*.003
    CORAL.append((f'arm_{i}',[q.tolist() for q in path],[r,r*.91,r*.70,r*.43,.009]))
CORAL_COLOR=[.63,.19,.085,1]
# Three continuous, tapering industrial hoses on a mounting rail.
HOSES=[]
for i in range(3):
    x=(i-1)*.26; z=(i-1)*.065
    HOSES.append((f'hose_{i}',[[x,.12,0],[x-.12,.33,.13+z],[x+.11,.57,.30+z],[x+.22,.78,.13+z],[x+.20,.97,0]],[.045,.038,.038,.038,.045]))
HOSE_COLORS=[[.065,.23,.27,1],[.50,.19,.045,1],[.10,.115,.14,1]]
