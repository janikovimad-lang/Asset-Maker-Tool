"""Small machine-readable tools index and JSON batch runner."""

from pathlib import Path
import inspect, json
from .common import require


def register(sub):
    p = sub.add_parser("audio", help="Offline Foley, short API and batch export")
    commands = p.add_subparsers(dest="operation", required=True)
    tools = commands.add_parser("tools")
    tools.add_argument("--compact", action="store_true")
    commands.add_parser("help").add_argument("name")
    commands.add_parser("analyze").add_argument("file")
    b = commands.add_parser("batch")
    b.add_argument("file")
    b.add_argument("--out", required=True)


def run(args):
    from . import foley

    names = "body body_from_model contact vary detail from_field sequence analyze match search batch export".split()
    if args.operation == "batch":
        spec = json.loads(Path(args.file).read_text(encoding="utf-8-sig"))
        return foley.batch(out=args.out, **spec)
    if args.operation == "analyze":
        p = foley.analyze(args.file)
        return {k: v for k, v in p.items() if k not in ("spectrum", "envelope")}
    if args.operation == "tools":
        if args.compact:
            return {
                "module": "amt.foley",
                "tools": names,
                "actions": foley.ACTIONS,
                "materials": list(foley.PROFILES),
            }
        return {n: str(inspect.signature(getattr(foley, n))) for n in names}
    require(args.name in names, "Use audio tools to list operations")
    fn = getattr(foley, args.name)
    info = {"signature": args.name + str(inspect.signature(fn)), "help": fn.__doc__}
    if args.name in ("contact", "body"):
        info.update(
            body=str(inspect.signature(foley.Body)),
            forms=list(foley.FORMS),
            materials=list(foley.PROFILES),
            actions=foley.ACTIONS,
        )
    if args.name == "detail":
        info["kinds"] = foley.DETAILS
    return info
