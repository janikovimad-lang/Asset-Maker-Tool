import argparse
import ast
import json
import re
from importlib.resources import files
from pathlib import Path

import pytest
from amt import __version__
from amt.catalog import catalog, guide
from amt.registry import recipes
from amt.authoring import capabilities
from amt.cli import main

ROOT=Path(__file__).resolve().parents[1]
GUIDES=ROOT/'docs/best_practices'
OPERATIONS=json.loads(files('amt').joinpath('authoring_guidance.json').read_text(encoding='utf-8'))

@pytest.mark.parametrize('kind',list(recipes()))
def test_recipe_advice_matches_actual_catalog(kind):
    g=guide(kind); b=g['best_practices']; page=ROOT/b['documentation']
    assert page==GUIDES/'recipes'/f'{kind}.md' and page.is_file()
    text=page.read_text(encoding='utf-8')
    for key in ('choose_when','avoid_when','parameter_strategy','acceptance_checks','alternatives'):
        assert len(b[key])>=35 and b[key] in text
    assert set(b['nested_operations'])==set(g.get('nested_contracts',{}))
    assert all(v in text for v in b['nested_operations'].values())
    assert all(v in text for v in b['operation_choices'].values())
    assert all(f'| `{param}` |' in text for param in g['parameters'])
    # The illustrative manifest exactly matches the tested catalog example.
    raw=text.split('## Reproducible starting point',1)[1].split('```json\n',1)[1].split('\n```',1)[0]
    assert json.loads(raw)==g['example']['manifest']
    assert g['example']['run_command'] in text
    assert g['limitations'] in text and g['outputs'] in text


def test_complete_counts_and_index():
    c=catalog(); counts=OPERATIONS['counts']; assert OPERATIONS['version']==__version__
    assert set(c)==set(recipes())
    assert counts['recipes']==len(c)
    assert counts['parameters']==sum(len(x['parameters']) for x in c.values())
    assert counts['nested_contracts']==sum(len(x.get('nested_contracts',{})) for x in c.values())
    assert counts['operation_choices']==sum(len(x['best_practices']['operation_choices']) for x in c.values())
    index=(GUIDES/'RECIPE_INDEX.md').read_text()
    assert set(re.findall(r'\(recipes/([^)]*)\.md\)',index))==set(c)
    assert counts['cli_commands']==len(OPERATIONS['cli'])
    assert counts['python_operations']==len(OPERATIONS['python'])
    assert counts['source_symbols']==len(OPERATIONS['source_inventory'])
    assert all(OPERATIONS['source_inventory'][k]['documented'] for k in OPERATIONS['python'])


def test_cli_actual_commands_and_usage(monkeypatch):
    class Capture(Exception): pass
    box=[]
    def capture(self,*args,**kwargs):box.append(self);raise Capture
    monkeypatch.setattr(argparse.ArgumentParser,'parse_args',capture)
    with pytest.raises(Capture):main([])
    sub=next(x for x in box[0]._actions if isinstance(x,argparse._SubParsersAction))
    assert set(sub.choices)==set(OPERATIONS['cli'])
    for k,p in sub.choices.items():
        usage=' '.join(p.format_usage().strip().removeprefix('usage: ').split())
        entry=OPERATIONS['cli'][k]
        # Compare actual argument contract; usage formatting can differ between Python versions.
        arguments=[{'dest':a.dest,'flags':list(a.option_strings),'nargs':a.nargs,'required':a.required,'choices':list(a.choices) if a.choices is not None else None} for a in p._actions if a.dest!='help']
        assert arguments==entry['arguments']
        assert entry['usage'].startswith('amt '+k)
        assert all(entry[s] for s in ('purpose','caution','verify'))


def test_source_inventory_matches_definitions():
    expected={}
    for f in (ROOT/'amt').glob('*.py'):
        if f.name in ('__init__.py','__main__.py'):continue
        tree=ast.parse(f.read_text())
        for n in tree.body:
            if not isinstance(n,(ast.FunctionDef,ast.ClassDef)) or n.name.startswith('_'):continue
            k=f'{f.stem}.{n.name}';expected[k]=f'amt/{f.name}:{n.lineno}'
            if isinstance(n,ast.ClassDef):
                for x in n.body:
                    if isinstance(x,ast.FunctionDef) and (not x.name.startswith('_') or x.name=='__call__'):
                        expected[k+'.'+x.name]=f'amt/{f.name}:{x.lineno}'
    assert {k:v['source'] for k,v in OPERATIONS['source_inventory'].items()}==expected
    for k,v in OPERATIONS['python'].items():
        assert v['source']==expected[k] and len(v['guidance'])>=40
        assert f'`amt.{k}`' in (GUIDES/'PYTHON_API.md').read_text()
    # Important established documented APIs are not classified as merely internal.
    for k in ('project.build','delivery.deliver','authoring.AuthoringProject.instantiate','geometry.Mesh.validate','glb.Writer.add','surface_fields.evaluate_fields','organic_geometry.sweep','audio_loudness.master_buffer','motion_quality.review_motion','fluid_motion.simulate_pool'):
        assert k in OPERATIONS['python']


def test_relative_links_resolve():
    for p in [ROOT/'AGENTS.md', ROOT/'README.md', *(ROOT/'docs').rglob('*.md')]:
        for link in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf-8')):
            if link.startswith(('https:','http:','#')):continue
            assert (p.parent/link.split('#')[0]).is_file(), (p,link)


def test_public_discovery_compatibility(capsys):
    assert main(['describe','fluid.compose'])==0
    d=json.loads(capsys.readouterr().out)
    assert d['best_practices']['operation_choices']['pool']
    assert set(d['best_practices']['nested_operations'])==set(d['nested_contracts'])
    assert main(['describe','fluid.compose','--brief'])==0
    brief=json.loads(capsys.readouterr().out)
    assert 'best_practices' not in brief and 'parameters' not in brief
    assert 'best_practices' in capabilities('fluid.')['fluid.compose']
    d=guide('fluid.compose'); d['best_practices'].clear()
    assert guide('fluid.compose')['best_practices']
