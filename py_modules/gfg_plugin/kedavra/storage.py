# SPDX-License-Identifier: GPL-3.0-or-later
"""Space-aware staging for the atomic Gamescope installer.

Never execute out of a user's home. Keep the executable, ld.so, service
and control state in /var. Only new shared libraries may overflow into
a private generation owned by the installer directly under the /home
mount. Activation and rollback switch the relative links with the runtime.
"""
import errno
import os
from pathlib import Path
import re
import shutil
import stat
import tempfile


POOL = ".kedavra-libraries"
LINK = ".kedavra-libs"
RESERVE = 128 * 1024
MIB = 1024 * 1024


def _trusted_dir(path):
    try:
        info = path.lstat()
    except OSError:
        return False
    return (stat.S_ISDIR(info.st_mode) and info.st_uid == os.geteuid()
            and not (info.st_mode & 0o022))


def _space(path, files):
    fs = os.statvfs(path)
    size = fs.f_frsize or fs.f_bsize
    need = sum(((f.stat().st_size + size - 1) // size) * size for f in files)
    return need + RESERVE, fs.f_bavail * size


def _message(path, need, free):
    return (f"Insufficient space on {path}: need {(need + MIB - 1)//MIB} MiB, "
            f"available {free//MIB} MiB. No engine changes were applied.")


def _same_volume(a, b):
    return a.stat().st_dev == b.stat().st_dev


def _reserve_store(home, stage, sources, problem):
    # The Steam account (usually /home/deck) must never be able to
    # substitute a library used by the privileged compositor or loader.
    if not _trusted_dir(home) or _same_volume(stage, home):
        raise RuntimeError(problem + " A separate, protected /home is unavailable.")
    opts = os.statvfs(home).f_flag
    if opts & (os.ST_RDONLY | os.ST_NOEXEC):
        raise RuntimeError(problem + " /home cannot host executable libraries.")
    pool = home / POOL
    try:
        pool.mkdir(mode=0o755)
        pool.chmod(0o755)
    except FileExistsError:
        pass
    if not _trusted_dir(pool) or _same_volume(stage, pool):
        raise RuntimeError(problem + " Unsafe library store.")
    need, free = _space(pool, sources)
    if need > free:
        raise RuntimeError(_message(home, need, free))
    store = Path(tempfile.mkdtemp(prefix="libs-", dir=pool))
    try:
        (stage / LINK).symlink_to(store, target_is_directory=True)
    except Exception:
        store.rmdir()
        raise
    return store


def discard(stage, root):
    """Delete only the discarded private generation. Never follow arbitrary links."""
    if not stage.exists():
        return
    if stage.is_symlink() or stage.name != "runtime.new":
        raise RuntimeError("Unexpected Gamescope staging directory")
    link = stage / LINK
    pool = root / "home" / POOL
    if link.is_symlink() and _trusted_dir(pool.parent) and _trusted_dir(pool):
        dest = Path(os.readlink(link))
        if (dest.parent == pool and re.fullmatch(r"libs-[a-zA-Z0-9_-]{8,64}", dest.name)
                and _trusted_dir(dest)):
            live = stage.parent / "runtime" / LINK
            if not live.is_symlink() or Path(os.readlink(live)) != dest:
                shutil.rmtree(dest)
    shutil.rmtree(stage)


def _reuse(installed, source, dest, mode):
    try:
        info = installed.lstat()
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid()
                or stat.S_IMODE(info.st_mode) != mode or info.st_size != source.stat().st_size):
            return False
        with source.open('rb') as a, installed.open('rb') as b:
            if not all(chunk == b.read(len(chunk)) for chunk in iter(lambda: a.read(262144), b"")):
                return False
        os.link(installed, dest)
        return True
    except FileNotFoundError:
        return False
    except OSError as exc:
        if exc.errno not in (errno.EXDEV, errno.EMLINK, errno.EPERM, errno.EOPNOTSUPP):
            raise
        return False


def stage_runtime(bundle, runtime, stage, root, loader):
    stage.mkdir()
    local, shared = [], []
    can_link = _trusted_dir(runtime) and _trusted_dir(runtime / 'lib')
    for source in bundle.rglob('*'):
        rel = source.relative_to(bundle)
        # All licence notices remain in the distributed Decky package.
        if rel.parts[:2] == ('share', 'licenses'):
            continue
        if rel.parts[0] == LINK or source.is_symlink():
            raise RuntimeError(f"Unexpected runtime entry: {rel}")
        dest = stage / rel
        if source.is_dir():
            dest.mkdir(exist_ok=True)
            continue
        if not source.is_file():
            raise RuntimeError(f"Invalid runtime file: {rel}")
        if rel.parent == Path("lib"):
            mode = 0o755 if source.name == loader else 0o644
            if can_link and _reuse(runtime / rel, source, dest, mode):
                continue
            if source.name != loader:
                shared.append((source, dest))
                continue
        local.append((source, dest))

    need, free = _space(stage, (s for s, _ in local + shared))
    if need > free:
        core, free = _space(stage, (s for s, _ in local))
        if core > free:
            raise RuntimeError(_message(runtime.parent, core, free))
        store = _reserve_store(root / 'home', stage, [s for s, _ in shared],
                               _message(runtime.parent, need, free))
        try:
            for src, dst in shared:
                lib = store / src.name
                # Do not import caller-controlled ACLs, xattrs or file capabilities.
                shutil.copyfile(src, lib)
                lib.chmod(0o644)
                dst.symlink_to(Path('..') / LINK / src.name)
            store.chmod(0o755)
        except OSError as exc:
            if exc.errno in (errno.ENOSPC, errno.EDQUOT):
                raise RuntimeError("No free blocks or inodes on /home. Previous engine retained.") from exc
            raise
    else:
        local.extend(shared)
    for src, dst in local:
        shutil.copy2(src, dst)
