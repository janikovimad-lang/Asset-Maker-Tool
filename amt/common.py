"""Small shared contracts; no engine or authoring backend imports."""
from dataclasses import dataclass
from pathlib import Path
import hashlib, json, math, re

class AssetError(ValueError):
    pass

def require(condition, message):
    if not condition:
        raise AssetError(message)

def json_decode(raw):
    """Strict finite JSON, including exponent overflow and duplicate keys."""
    def unique(pairs):
        out = {}
        for k, v in pairs:
            require(k not in out, f'Duplicate JSON key: {k}')
            out[k] = v
        return out
    def finite(token):
        value = float(token)
        require(math.isfinite(value), f'Invalid number: {token}')
        return value
    def invalid(token):
        raise AssetError(f'Invalid number: {token}')
    try:
        return json.loads(raw, object_pairs_hook=unique, parse_float=finite, parse_constant=invalid)
    except (ValueError, RecursionError) as e:
        if isinstance(e, AssetError): raise
        raise AssetError(f'Invalid JSON: {e}') from e


def json_read(path):
    return json_decode(Path(path).read_text(encoding='utf-8'))

def json_write(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')

def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()

def number(x, name, lo=None, hi=None):
    require(isinstance(x, (int, float)) and not isinstance(x, bool), f'{name}: expected finite number')
    try: value = float(x)
    except OverflowError as e: raise AssetError(f'{name}: expected finite number') from e
    require(math.isfinite(value), f'{name}: expected finite number')
    require(lo is None or x >= lo, f'{name}: minimum {lo}')
    require(hi is None or x <= hi, f'{name}: maximum {hi}')
    return value

def integer(x, name, lo, hi):
    require(isinstance(x, int) and (not isinstance(x, bool)) and (lo <= x <= hi), f'{name}: integer {lo}..{hi} required')
    return x

def vec(x, n, name, lo=None, hi=None):
    require(isinstance(x, (list, tuple)) and len(x) == n, f'{name}: expected {n} numbers')
    return [number(v, name, lo, hi) for v in x]

def fields(obj, allowed, required=()):
    require(isinstance(obj, dict), 'Expected object')
    require(not set(obj) - set(allowed), f'Unknown fields: {sorted(set(obj) - set(allowed))}')
    require(not set(required) - set(obj), f'Missing fields: {sorted(set(required) - set(obj))}')

def ident(x):
    require(isinstance(x, str) and re.fullmatch('[a-zA-Z][a-zA-Z0-9_-]{0,63}', x) is not None, f'Invalid identifier: {x!r}')
    require(x.upper() not in {'CON', 'PRN', 'AUX', 'NUL', *(f'COM{i}' for i in range(1,10)), *(f'LPT{i}' for i in range(1,10))}, f'Reserved identifier: {x}')
    return x

def safe_relative(root, path):
    require(isinstance(path, str) and bool(path), 'File path must be a nonempty string')
    root = Path(root).resolve()
    p = (root / path).resolve()
    require(p.is_relative_to(root) and (not Path(path).is_absolute()), f'Path outside project: {path}')
    require(p.is_file(), f'Missing input: {path}')
    return p

@dataclass(frozen=True)
class Context:
    source: Path
    output: Path
    built: dict

    def input(self, path):
        return safe_relative(self.source, path)

    def dependency(self, name):
        require(name in self.built, f'Asset not built or not declared as dependency: {name}')
        return self.built[name]

@dataclass(frozen=True)
class Recipe:
    name: str
    summary: str
    params: dict
    build: object
    optional: tuple = ()
