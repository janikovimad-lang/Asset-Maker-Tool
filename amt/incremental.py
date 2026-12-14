"""Small opt-in DAG for authoring. Version keys and dependency choices belong to callers."""

from hashlib import sha256
from pathlib import Path
from graphlib import TopologicalSorter
import json
import numpy as np
from .common import require


def fingerprint(value):
    """Fingerprint a file Path, bytes, numeric ndarray or finite JSON value by content."""
    h = sha256()
    if isinstance(value, Path):
        h.update(b"file")
        with value.open("rb") as f:
            for chunk in iter(lambda: f.read(1048576), b""):
                h.update(chunk)
    elif isinstance(value, np.ndarray):
        require(value.dtype.kind in "biufc", "Use numeric arrays")
        h.update(str((value.dtype.str, value.shape)).encode())
        h.update(np.ascontiguousarray(value).tobytes())
    elif isinstance(value, bytes):
        h.update(b"bytes" + value)
    else:
        h.update(
            json.dumps(
                value, sort_keys=True, allow_nan=False, separators=(",", ":")
            ).encode()
        )
    return h.hexdigest()


def plan(inputs, tasks, previous=None, *, missing=()):
    """Predict affected outputs in build order from source values and task (version, dependencies) pairs."""
    require(not set(inputs) & set(tasks), "Sources and tasks must be distinct")
    require(set(missing) <= set(tasks), "Unknown missing task")
    deps = {k: list(row[1]) for k, row in tasks.items()}
    keys = inputs.keys() | tasks.keys()
    require(all(set(v) <= keys for v in deps.values()), "Unknown dependency")
    state = {k: fingerprint(v) for k, v in inputs.items()}
    previous = previous or {}
    dirty = {k for k in state if state[k] != previous.get(k)}
    order = []
    why = {}
    for name in TopologicalSorter(deps).static_order():
        if name in inputs:
            continue
        parents = deps[name]
        state[name] = fingerprint([tasks[name][0], [(k, state[k]) for k in parents]])
        affected = [k for k in parents if k in dirty]
        if affected or name in missing or state[name] != previous.get(name):
            order.append(name)
            dirty.add(name)
            why[name] = affected or ["missing" if name in missing else "definition"]
    return dict(
        rebuild=order, reasons=why, state=state, removed=sorted(set(previous) - keys)
    )


def update(inputs, tasks, builders, cache, previous=None):
    """Run dirty callbacks against a staged cache. Publish only after all callbacks succeed."""
    report = plan(inputs, tasks, previous, missing=tasks.keys() - cache.keys())
    stage = {k: cache[k] for k in tasks if k in cache}
    for key in report["rebuild"]:
        stage[key] = builders[key](
            *(inputs[k] if k in inputs else stage[k] for k in tasks[key][1])
        )
    cache.clear()
    cache.update(stage)
    return report
