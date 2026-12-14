"""Check the English distribution, including embedded examples and generated records."""

import json
from pathlib import Path
import unicodedata

ROOT = Path(__file__).resolve().parents[1]


def test_documented_commands_match_catalogue():
    commands = json.loads((ROOT / "amt/authoring_guidance.json").read_text(encoding="utf8"))["cli"]
    reference = (ROOT / "docs/best_practices/CLI.md").read_text(encoding="utf8")
    for name, row in commands.items():
        entry = reference.split("## " + name + "\n", 1)[1].split("\n## ", 1)[0]
        assert row["purpose"] in entry and row["usage"] in entry, name


def test_distribution_language():
    # Detect common Central European spellings in tracked English text, including
    # normalized strings and escaped JSON. Keep mathematical symbols intact.
    marks = {chr(i) for i in (0x10D, 0x10F, 0x11B, 0x148, 0x159, 0x161, 0x165, 0x16F, 0x17E)}
    roots = ("amt", "docs", "scripts", "examples", "tests")
    paths = [p for p in ROOT.iterdir() if p.is_file()]
    for folder in roots:
        paths.extend((ROOT / folder).rglob("*"))
    for path in paths:
        if path.suffix not in {".md", ".py", ".json", ".gd", ".gdshaderinc", ".mjs",
                               ".glsl", ".wgsl", ".cmd", ".sh", ".toml"}:
            continue
        text = path.read_text(encoding="utf8")
        if path.suffix == ".json":
            text = json.dumps(json.loads(text), ensure_ascii=False)
        normalized = unicodedata.normalize("NFC", path.name + "\n" + text).casefold()
        assert marks.isdisjoint(normalized), path
