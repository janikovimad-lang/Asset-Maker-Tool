"""Conservative declared output families and preflight dependency links.

Only known reference positions are interpreted, never arbitrary strings.
Family matching is not equivalent to recipe-specific compatibility.
"""
from .models import DEFAULTS


def output_family(kind):
    if kind=='fluid.compose':return 'fluid'
    if kind=='vfx.optimize':return 'vfx_atlas'
    if kind=='vfx.mesh' or kind.split('.')[0] in ('model','character','rig','animation'):return 'model'
    if kind.startswith('audio.'):return 'audio' if kind=='audio.compress' else 'audio_takes'
    if kind.startswith('material.'):return 'material'
    if kind.startswith('texture.'):return 'texture'
    if kind.startswith('particle.') or kind=='image.atlas':return 'sprite_atlas'
    if kind=='image.sprite':return 'sprite'
    if kind.startswith('vfx.'):return 'flipbook'
    return 'unknown'


def dependency_contract_issues(a, kinds):
    p=a['params'];kind=a['kind'];declared=a.get('depends',[]);issues=[]
    def ref(v,families,where,preset=False):
        if preset and not isinstance(v,str):return
        if preset and v in DEFAULTS:return
        if not isinstance(v,str) or v not in declared:
            issues.append(f'{where} must name a declared dependency');return
        family=output_family(kinds[v]);
        if family not in families:issues.append(f'{where}: {v} has output family {family}; expected {" or ".join(families)}')
    def mat(v,where):
        if isinstance(v,dict) and 'source' in v:
            ref(v['source'],('material',),where+'.source')
        else:
            ref(v,('material',),where,True)
    def obj(v):return v if isinstance(v,dict) else {}
    def seq(v):return v if isinstance(v,list) else []
    def mat_fields(d,keys,where):
        for k in keys:
            if k in d:mat(d[k],where+'.'+k)
    if output_family(kind)=='model':
        for k in ('asset','motion_asset'):
            if k in p:ref(p[k],('model',),k)
    if kind in ('model.prop','model.pipe','model.mesh','model.terrain','model.industrial','model.rock','model.vegetation','model.profile','model.gear','model.architecture','model.tree','model.fern','model.fungus','character.robot','model.solid'):
        mat_fields(p,('material','accent','bark','foliage','cap','stem','gills','armor','joint','trim','lens'),'params')
    if kind=='model.solid':
        for slot,v in obj(obj(p.get('surfaces')).get('slots')).items():
            mat(v,'surfaces.slots.'+slot)
    if kind=='model.assembly':
        for i,d in enumerate(seq(p.get('parts'))):mat_fields(obj(d),('material',),f'parts[{i}]')
    if kind=='model.compose':
        for check in seq(p.get('checks')):
            if obj(check).get('kind')=='material_matches':
                ref(check.get('reference'),('model',),'material_matches.reference')
        aliases=obj(p.get('materials'));defs=obj(p.get('definitions'))
        def alias(v,where):mat(aliases.get(v,v) if isinstance(v,str) else v,where)
        for i,d in enumerate(seq(p.get('parts'))):
            d=obj(d);definition=d.get('definition');g=obj(defs.get(definition)) if isinstance(definition,str) else {}
            for label,x in ((f'parts[{i}]',d),(f'definitions.{definition}',g)):
                if 'material' in x:alias(x['material'],label+'.material')
                for slot,v in obj(x.get('slots')).items():alias(v,label+'.slots.'+slot)
            for j,finish in enumerate(seq(obj(d.get('repeat')).get('finishes'))):
                finish=obj(finish); label=f'parts[{i}].repeat.finishes[{j}]'
                if 'material' in finish:alias(finish['material'],label+'.material')
                for slot,v in obj(finish.get('slots')).items():alias(v,label+'.slots.'+slot)
            shape=obj(g.get('geometry'))
            if shape.get('shape')=='asset':ref(shape.get('asset'),('model',),f'definitions.{definition}.geometry.asset')
    if kind=='model.organic':
        for i,group in enumerate(seq(p.get('fusion'))):
            if 'material' in obj(group):mat(group['material'],f'fusion[{i}].material')
        for i,d in enumerate(seq(p.get('parts'))):
            d=obj(d)
            for v in seq(d.get('materials',[d.get('material')])):mat(v,f'parts[{i}].materials')
    if kind=='material.layered':
        ref(p.get('base'),('material',),'base')
        for i,d in enumerate(seq(p.get('layers'))):ref(obj(d).get('material'),('material',),f'layers[{i}].material')
    if kind=='material.compose':
        for i,d in enumerate([p.get('base')]+seq(p.get('layers'))):
            if 'material' in obj(d):ref(d['material'],('material',),f'surface[{i}].material')
    if kind=='vfx.optimize':ref(p.get('asset'),('flipbook','sprite_atlas','vfx_atlas'),'asset')
    if kind=='material.optimize':ref(p.get('material'),('material',),'material')
    if kind=='fluid.compose' and 'material_asset' in p:ref(p['material_asset'],('material',),'material_asset')
    if kind=='texture.channels':
        for k,v in obj(p.get('channels')).items():
            if 'asset' in obj(v):ref(v['asset'],('material','texture'),f'channels.{k}.asset')
    if kind in ('audio.mix','audio.master','audio.variations','audio.compose','audio.loudness'):
        sources=[p.get('source')]+[obj(x).get('source') for x in seq(p.get('layers'))]
        for i,d in enumerate(sources):
            if 'asset' in obj(d):ref(d['asset'],('audio_takes',),f'audio source[{i}].asset')
    return list(dict.fromkeys(issues))
