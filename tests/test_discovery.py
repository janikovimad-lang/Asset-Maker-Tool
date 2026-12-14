"""Protect the AI entry point against drift from the installed toolkit."""
import argparse
import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from amt.cli import main
from amt.registry import recipes


def overview(*args):
    output = io.StringIO()
    with redirect_stdout(output):
        status = main(['overview', *args])
    if status:
        raise AssertionError(f'overview exited with {status}')
    return json.loads(output.getvalue())


class DiscoveryTests(unittest.TestCase):
    def test_inventory_matches_live_entry_points(self):
        report = overview()
        names = [entry['kind'] for entries in report['recipes'].values() for entry in entries]
        self.assertCountEqual(names, recipes().keys())
        with patch.object(argparse.ArgumentParser, 'parse_args', autospec=True,
                          side_effect=RuntimeError('parser captured')) as parse:
            with self.assertRaisesRegex(RuntimeError, 'parser captured'):
                main([])
        parser = parse.call_args.args[0]
        sub = next(a for a in parser._actions if isinstance(a, argparse._SubParsersAction))
        self.assertEqual(set(report['commands']), set(sub.choices))

    def test_parameter_search_and_empty_result(self):
        report = overview('--query', 'ORGANIC anchors')
        self.assertIn('model.organic', [entry['kind'] for entry in report['recipes']['model']])
        empty = overview('--query', 'unmatched-401-search')
        self.assertEqual((empty['recipes'], empty['commands']), ({}, {}))


def test_collapse_and_godot():
    from amt.discovery import _find
    output = io.StringIO()
    with redirect_stdout(output):
        assert main(["find", "collapse"]) == 0
    assert json.loads(output.getvalue()) == _find("collapse")
    for query in ["collapse", "structural collapse", "collapsing", "cave in", "collapse in:support"]:
        assert _find(query)[0].startswith("fracture.Support.load(")
    assert not _find("collapse out:mesh")
    assert _find("godot particles")[0].startswith("Godot particle_frame(")
    assert _find("js particles")[0].startswith("JS particleFrame(")
    assert any("read_runtime" in name for name in _find("godot runtime"))
