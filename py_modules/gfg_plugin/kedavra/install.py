# SPDX-License-Identifier: GPL-3.0-or-later
"""Install, rollback and diagnostics of the KEDAVRA Gamescope runtime, run from the
Decky backend (as root). Everything comes from the plugin zip: runtime/ holds the
patched gamescope, gamescopectl and their bundled libraries.

Install never modifies the read-only system image:
  * the runtime is copied to /var/lib/kedavra/runtime (writable, not nosuid);
  * a boot unit bind-mounts runtime/bin/gamescope over /usr/bin/gamescope before the
    Gaming Mode session starts; the mount lives in memory only;
  * boot watchdog: a boot that mounts KEDAVRA starts a "trial". If the patched
    Gamescope never writes its status file during that boot, the next boot skips
    the mount and records an automatic rollback. So a Gaming Mode that does not come
    up is fixed by holding the power button and rebooting.
"""
import json
import ctypes
import errno
import stat
import os
import shutil
import subprocess
import time
from pathlib import Path

from . import compatible_status
from ..paths import ECLIPSE_RUNTIMES


UNIT_NAME = "kedavra-gamescope.service"
LOADER = "ld-linux-x86-64.so.2"
SYS_NICE_BIT = 23
DISPLAY_SCRIPTS = b"/usr/share/gamescope/scripts"
LEGACY_LIMITS = "# KEDAVRA system profile (GFG Extreme): removed with the engine\n* hard memlock 2147484\n* soft memlock 2147484\n"

BOOT_SH = """#!/bin/sh
# KEDAVRA boot step (written by the Decky plugin). Bind-mounts the patched Gamescope
# over /usr/bin/gamescope for this boot only, with an automatic rollback guard.
S={state}
BIN={runtime}/bin/gamescope
LOADER={runtime}/lib/{loader}
mkdir -p "$S"
[ -f "$S/disabled" ] && exit 0
if [ -f "$S/trial" ] && [ ! -f "$S/healthy" ]; then
	date -u +%Y-%m-%dT%H:%M:%SZ > "$S/auto_rollback"
	echo "previous boot with KEDAVRA never became healthy" >> "$S/auto_rollback"
	touch "$S/disabled"
	rm -f "$S/trial"
	exit 0
fi
rm -f "$S/healthy"
[ -x "$BIN" ] && [ -x "$LOADER" ] || exit 0
if ! "$LOADER" --list "$BIN" > "$S/ldd" 2>&1 || grep -q 'not found' "$S/ldd"; then
	mv "$S/ldd" "$S/ldd_failed"
	exit 0
fi
"$BIN" --version > "$S/version" 2>&1 || exit 0
findmnt -n /usr/bin/gamescope >/dev/null 2>&1 || mount --bind "$BIN" /usr/bin/gamescope
touch "$S/trial"
"""

UNIT = """[Unit]
Description=KEDAVRA frame generation: patched Gamescope for this boot
Before=display-manager.service graphical.target
After=local-fs.target

[Service]
Type=oneshot
ExecStart=/bin/sh {boot}
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
"""


# Decky's own runtime sets these for its bundled libraries (an older libstdc++ among
# them). Inherited by our tools they override the runtime's RUNPATH: gamescopectl then
# fails with "undefined symbol ... GLIBCXX_3.4.35".
LOADER_VARS = ("LD_LIBRARY_PATH", "LD_PRELOAD", "LD_AUDIT", "PYTHONHOME", "PYTHONPATH")


def clean_env(env=None):
    env = dict(os.environ if env is None else env)
    for k in LOADER_VARS:
        env.pop(k, None)
    return env


def _run(argv, timeout=20, env=None, **kw):
    try:
        r = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, env=clean_env(env), **kw)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except (OSError, subprocess.TimeoutExpired) as e:
        return -1, str(e)


class Installer:
    def __init__(self, plugin_dir, home, uid=1000, root=Path("/"), run=_run):
        self.plugin_dir = Path(plugin_dir)
        self.bundle = self.plugin_dir / "runtime"
        self.home = Path(home)
        self.uid = uid
        self.root = Path(root)
        self.var = self.root / "var/lib/kedavra"
        self.runtime = self.var / "runtime"
        self.state = self.var / "state"
        self.unit = self.root / "etc/systemd/system" / UNIT_NAME
        self.boot = self.var / "boot.sh"
        # Lite does not tune the OS. Remove the previous managed persistent
        # configuration on install; the old per-boot settings expire at reboot.
        self.previous_profile = self.root / "run/kedavra/profile-orig"
        self.previous_limits = self.root / "etc/security/limits.d/90-kedavra-memlock.conf"
        self.target = self.root / "usr/bin/gamescope"
        self.status_file = self.root / f"run/user/{uid}/kedavra-status.json"
        self.run = run

    # ------------------------------------------------------------------ helpers

    def bundled_version(self):
        p = self.bundle / "VERSION"
        return p.read_text().strip() if p.exists() else "unknown"

    def installed_version(self):
        p = self.runtime / "VERSION"
        return p.read_text().strip() if p.exists() else None

    @staticmethod
    def _loader(runtime, *args):
        # The runtime carries its own glibc. The system ldd would check it against the
        # system glibc, so the bundled loader resolves it instead, from the runtime's own
        # lib/ (its interpreter and RUNPATH name the installed location only).
        lib = Path(runtime) / "lib"
        return [str(lib / LOADER), "--library-path", str(lib), *map(str, args)]

    @staticmethod
    def _fix_modes(runtime):
        # Decky unpacks the zip without file modes; the loader must be executable.
        runtime = Path(runtime)
        runtime.chmod(0o755)
        for directory in ("bin", "lib"):
            folder = runtime / directory
            folder.chmod(0o755)
            for path in folder.iterdir():
                mode = 0o755 if directory == "bin" or path.name == LOADER else 0o644
                if stat.S_IMODE(path.stat().st_mode) != mode:
                    path.chmod(mode)

    def _missing_libs(self, runtime):
        runtime = Path(runtime)
        if not (runtime / "lib" / LOADER).exists():
            return [f"runtime has no lib/{LOADER}: the zip was built by an old version"]
        missing = []
        for name in ("gamescope", "gamescopectl"):
            rc, out = self.run(self._loader(runtime, "--list", runtime / "bin" / name))
            errors = [line.strip() for line in out.splitlines() if "not found" in line]
            if rc and not errors:
                errors.append(out.strip()[-400:] or f"loader exited with code {rc}")
            missing.extend(f"{name}: {error}" for error in errors)
        return missing

    def _mounted(self):
        rc, out = self.run(["findmnt", "-n", "-o", "SOURCE", str(self.target)])
        return rc == 0 and out.strip() != ""

    def _mounted_ours(self):
        # A bind mount pins an inode, even after an atomic runtime exchange.
        # Comparing inodes distinguishes the previous edition from this bundle.
        try:
            target = self.target.stat()
            runtime = (self.runtime / "bin/gamescope").stat()
            return (target.st_dev, target.st_ino) == (runtime.st_dev, runtime.st_ino)
        except OSError:
            return False

    def _gamescope_procs(self):
        procs = []
        proc = self.root / "proc"
        try:
            entries = list(proc.iterdir())
        except OSError:
            return procs
        for d in entries:
            if not d.name.isdigit():
                continue
            try:
                if (d / "comm").read_text().strip() not in ("gamescope", "gamescope-wl"):
                    continue
                st = os.stat(d / "exe")
                cap = 0
                for line in (d / "status").read_text().splitlines():
                    if line.startswith("CapEff:"):
                        cap = int(line.split()[1], 16)
                procs.append({"pid": int(d.name), "dev": st.st_dev, "ino": st.st_ino,
                              "sys_nice": bool(cap >> SYS_NICE_BIT & 1)})
            except (OSError, ValueError):
                continue
        return procs

    def _ours(self, p):
        try:
            st = os.stat(self.runtime / "bin/gamescope")
        except OSError:
            return False
        return p["dev"] == st.st_dev and p["ino"] == st.st_ino

    def status_age(self):
        try:
            return time.time() - self.status_file.stat().st_mtime
        except OSError:
            return None

    def mark_healthy(self):
        """Called periodically by the plugin: the patched Gamescope is writing status."""
        trial, healthy = self.state / "trial", self.state / "healthy"
        if not trial.exists() or (self.state / "disabled").exists():
            return False
        if healthy.exists():
            return True
        if not self._mounted_ours():
            return False
        try:
            with self.status_file.open("r", encoding="utf-8") as handle:
                raw = handle.read(1024 * 1024 + 1)
                stamp = os.fstat(handle.fileno()).st_mtime
            status = json.loads(raw) if len(raw) <= 1024 * 1024 else None
            if (not isinstance(status, dict) or status.get("lite_capable") is not True
                    or not -1 <= time.time() - stamp < 5 or stamp < trial.stat().st_mtime):
                return False
            if self.bundled_version() in ECLIPSE_RUNTIMES and (
                    not compatible_status(status)
                    or self.installed_version() != self.bundled_version()):
                return False
            healthy.touch()
            return True
        except (OSError, ValueError, UnicodeError):
            return False

    # ------------------------------------------------------------------ actions

    def _stage_runtime(self, tmp):
        """Share byte-identical installed libraries. Keep binaries and capabilities private."""
        copies = []
        tmp.mkdir()
        for source in self.bundle.rglob("*"):
            relative = source.relative_to(self.bundle)
            # The complete notices ship in the Decky tree. They aren't runtime
            # inputs and a second copy can exhaust SteamOS's small /var.
            if relative.parts[:2] == ("share", "licenses"):
                continue
            dest = tmp / relative
            if source.is_dir():
                dest.mkdir(exist_ok=True)
                continue
            installed = self.runtime / relative
            if relative.parent == Path("lib") and not self.runtime.is_symlink() and not installed.parent.is_symlink():
                mode = 0o755 if relative.name == LOADER else 0o644
                try:
                    info = installed.lstat()
                    if (stat.S_ISREG(info.st_mode) and info.st_uid == os.geteuid()
                            and stat.S_IMODE(info.st_mode) == mode and info.st_size == source.stat().st_size):
                        with source.open("rb") as a, installed.open("rb") as b:
                            if all(chunk == b.read(len(chunk)) for chunk in iter(lambda: a.read(262144), b"")):
                                os.link(installed, dest)
                                continue
                except FileNotFoundError:
                    pass
                except OSError as exc:
                    if exc.errno not in (errno.EXDEV, errno.EMLINK, errno.EPERM, errno.EOPNOTSUPP):
                        raise
            copies.append((source, dest))
        fs = os.statvfs(tmp)
        block = fs.f_frsize or fs.f_bsize
        required = sum(((src.stat().st_size + block - 1) // block) * block for src, _ in copies)
        required += 64 * 1024  # activation scripts and metadata
        free = fs.f_bavail * block
        if required > free:
            raise RuntimeError(f"Insufficient space on {self.var}: need {(required+1048575)//1048576} MiB, "
                               f"available {free//1048576} MiB. No engine changes were applied.")
        for source, dest in copies:
            shutil.copy2(source, dest)

    def install(self):
        if not (self.bundle / "bin/gamescope").exists():
            raise RuntimeError("the plugin zip has no runtime/bin/gamescope")
        if not self.target.exists():
            raise RuntimeError(f"{self.target} not found: is this SteamOS Gaming Mode?")
        # A previous KEDAVRA edition may still be mounted. Do not unmount it live.
        # Its per-boot /proc and /sys tuning disappears at reboot. Replace its
        # persistent boot unit and managed memlock file in the same transaction.
        installed = self.installed_version()
        switching = bool(installed and not installed.startswith("kedavra-4.1.0-Lite")
                         and not (installed in ECLIPSE_RUNTIMES and self.bundled_version() in ECLIPSE_RUNTIMES))
        managed_limits = False
        if self.previous_limits.is_symlink():
            raise RuntimeError("Unexpected symlink at the previous KEDAVRA memlock file")
        if self.previous_limits.exists():
            if self.previous_limits.read_text() != LEGACY_LIMITS:
                raise RuntimeError("Previous KEDAVRA memlock file has custom contents; refusing to overwrite it")
            managed_limits = True
        self.var.mkdir(parents=True, exist_ok=True)
        tmp = self.var / "runtime.new"
        if tmp.exists():
            shutil.rmtree(tmp)
        try:
            self._stage_runtime(tmp)
        except Exception as exc:
            if tmp.exists():
                shutil.rmtree(tmp)
            if isinstance(exc, OSError) and exc.errno == errno.ENOSPC:
                raise RuntimeError(f"No free blocks or inodes on {self.var}. Free space there and retry.") from exc
            raise
        try:
            self._fix_modes(tmp)
            missing = self._missing_libs(tmp)
            if missing:
                raise RuntimeError("Gamescope KEDAVRA would not start, missing libraries: " + "; ".join(missing[:6]))
            rc, out = self.run(self._loader(tmp, tmp / "bin/gamescope", "--version"), env={**clean_env(), "LD_BIND_NOW": "1"})
            if rc != 0:
                raise RuntimeError("Gamescope KEDAVRA --version failed: " + out.strip()[-400:])
            rc, out = self.run(["setcap", "cap_sys_nice=eip", str(tmp / "bin/gamescope")])
            if rc != 0:
                raise RuntimeError("setcap: " + out.strip()[-300:])
        except Exception:
            if tmp.exists():
                shutil.rmtree(tmp)
            raise
        previous = self.runtime.exists()
        scripts = (self.boot, self.unit)
        if managed_limits:
            scripts += (self.previous_limits,)
        # Before publication, any backup/exchange failure leaves the
        # previous runtime authoritative and removes the unused stage.
        try:
            backup = {p: (p.read_bytes(), stat.S_IMODE(p.stat().st_mode)) if p.exists() else None for p in scripts}
            if previous:
                self._exchange_runtime(tmp)
            else:
                tmp.rename(self.runtime)
        except Exception:
            if tmp.exists():
                shutil.rmtree(tmp)
            raise
        try:
            self.var.chmod(0o755)
            self.state.mkdir(parents=True, exist_ok=True)
            self.boot.write_text(BOOT_SH.format(state=self.state, runtime=self.runtime, loader=LOADER))
            self.unit.parent.mkdir(parents=True, exist_ok=True)
            self.unit.write_text(UNIT.format(boot=self.boot))
            if managed_limits:
                self.previous_limits.unlink()
            for args in (["systemctl", "daemon-reload"], ["systemctl", "enable", UNIT_NAME]):
                rc, out = self.run(args)
                if rc:
                    raise RuntimeError(f"{' '.join(args)}: {out.strip()[-300:]}")
        except Exception:
            if previous:
                self._exchange_runtime(tmp)
            else:
                self.runtime.rename(tmp)
            for path, content in backup.items():
                if content is None:
                    path.unlink(missing_ok=True)
                else:
                    path.write_bytes(content[0])
                    path.chmod(content[1])
            self.run(["systemctl", "daemon-reload"])
            if tmp.exists():
                shutil.rmtree(tmp)
            raise
        if tmp.exists():
            shutil.rmtree(tmp)
        for f in ("disabled", "trial", "healthy", "auto_rollback", "ldd_failed"):
            (self.state / f).unlink(missing_ok=True)
        return {"installed": self.bundled_version(), "needs_reboot": True, "replaced_previous": switching or managed_limits or self.previous_profile.exists(),
                "message": "Installed. Reboot the Deck: Gaming Mode will start with Gamescope KEDAVRA."}

    def _exchange_runtime(self, other):
        exchange = getattr(ctypes.CDLL(None, use_errno=True), "renameat2", None)
        if exchange is None:
            raise RuntimeError("Atomic runtime upgrade is unavailable")
        if exchange(-100, os.fsencode(other), -100, os.fsencode(self.runtime), 2):
            err = ctypes.get_errno()
            raise OSError(err, os.strerror(err), str(self.runtime))

    def uninstall(self):
        self.run(["systemctl", "disable", UNIT_NAME])
        self.unit.unlink(missing_ok=True)
        self.run(["systemctl", "daemon-reload"])
        self.state.mkdir(parents=True, exist_ok=True)
        (self.state / "disabled").touch()
        mounted = self._mounted()
        return {"ok": True, "needs_reboot": mounted,
                "message": "Removed. Reboot the Deck to return to the stock Gamescope." if mounted
                else "Removed. The stock Gamescope is active."}

    def reboot(self):
        self.run(["systemctl", "reboot"])
        return {"rebooting": True}

