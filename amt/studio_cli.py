"""Small modelling tool index, preview and keyword lookup."""

import argparse, inspect, importlib, re
from .common import require

_MODULES = {
    "runtime": ["runtime"],
    "layout": ["layout"],
    "geometry": ["atelier", "joinery", "lookdev", "planar"],
    "material": ["patina"],
    "destruction": ["fracture", "volume"],
    "particles": ["particles", "reactions"],
    "events": ["events", "reactions"],
}


def register(sub):
    for key in _MODULES:
        cmds = sub.add_parser(key, help="AMT 1.0.0 " + key).add_subparsers(
            dest="operation", required=True
        )
        cmds.add_parser("tools").add_argument("--compact", action="store_true")
        cmds.add_parser("help").add_argument("name")
        if key == "geometry":
            r = cmds.add_parser("preview")
            r.add_argument("file")
            r.add_argument("--out", required=True)
            r.add_argument("--mode", default="beauty")
            r.add_argument("--size", type=int, default=384)
            r.add_argument("--views", nargs="+", default=["perspective"])
    find = sub.add_parser("find", help="Compact authoring lookup")
    find.add_argument("query")
    find.add_argument("--why", action="store_true")
    find.add_argument("--limit", type=int, default=5)
    find.add_argument("--to")


def run(args):
    if args.command == "geometry" and args.operation == "preview":
        from .lookdev import render

        im = render(args.file, args.out, args.views, args.size, args.mode)
        return dict(file=args.out, size=im.size)
    if args.command == "find":
        from .discovery import search, connect

        if args.to:
            return connect(args.query, args.to)
        results = search(args.query, limit=args.limit)
        return results if args.why else [x["signature"] for x in results]
    entries = {}
    for name in _MODULES[args.command]:
        m = importlib.import_module("." + name, __package__)
        items = {
            k: f
            for k, f in vars(m).items()
            if not k.startswith("_")
            and (
                inspect.isfunction(f)
                or (
                    name in ("events", "particles", "fracture", "volume", "layout")
                    and inspect.isclass(f)
                )
            )
            and f.__module__ == m.__name__
        }
        if name in ("particles", "events", "fracture", "volume", "layout"):
            for key, cls in list(items.items()):
                if inspect.isclass(cls):
                    for method, fn in vars(cls).items():
                        if isinstance(fn, classmethod):
                            fn = getattr(cls, method)
                        if (
                            inspect.isfunction(fn) or inspect.ismethod(fn)
                        ) and not method.startswith("_"):
                            items[key + "." + method] = fn
        if args.operation == "help" and args.name in items:
            f = items[args.name]
            return dict(
                call=name + "." + args.name + str(inspect.signature(f)),
                purpose=f.__doc__,
            )
        elif args.operation == "tools":
            entries[name] = (
                list(items)
                if args.compact
                else {k: str(inspect.signature(f)) for k, f in items.items()}
            )
    require(entries, "Unknown operation")
    return entries
