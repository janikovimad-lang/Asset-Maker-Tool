"""Publish completed files/directories without replacing an existing target."""
import ctypes
import errno
import os
import sys
from pathlib import Path
from .common import AssetError, require


def publish_file(source, target):
    """Atomic create-if-absent, on a filesystem supporting hard links."""
    try:
        os.link(source, target)
    except FileExistsError as e:
        raise AssetError(f'Output already exists: {target}') from e
    except OSError as e:
        raise AssetError(f'Cannot publish without overwrite on this filesystem: {e}') from e


def publish_directory(source, target):
    """Atomic no-replace rename, fail closed on unsupported platforms/filesystems."""
    source, target = Path(source), Path(target)
    if os.name == 'nt':
        try: os.rename(source, target)
        except FileExistsError as e: raise AssetError(f'Output already exists: {target}') from e
        return
    libc = ctypes.CDLL(None, use_errno=True)
    if sys.platform.startswith('linux') and hasattr(libc, 'renameat2'):
        f = libc.renameat2
        f.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
        f.restype = ctypes.c_int
        rc = f(-100, os.fsencode(source), -100, os.fsencode(target), 1)
    elif sys.platform == 'darwin' and hasattr(libc, 'renamex_np'):
        f = libc.renamex_np
        f.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint]
        f.restype = ctypes.c_int
        rc = f(os.fsencode(source), os.fsencode(target), 4)
    else:
        raise AssetError('Atomic no-replace directory publication unavailable on this platform')
    if rc:
        code = ctypes.get_errno()
        if code in (errno.EEXIST, errno.ENOTEMPTY): raise AssetError(f'Output already exists: {target}')
        raise AssetError(f'Cannot publish directory without overwrite: {os.strerror(code)}')


def fresh_preview(target):
    path = Path(target).absolute()
    require(not path.exists() and not path.is_symlink(), 'Choose a fresh preview output')
    resolved = path.resolve()
    for parent in resolved.parents:
        require(not ((parent / 'manifest.json').is_file() and (parent / 'assets').is_dir()), 'Preview must be outside a build directory')
        require(not (parent / 'asset.json').is_file(), 'Preview must be outside an asset directory')
    return resolved
