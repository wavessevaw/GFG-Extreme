# SPDX-License-Identifier: GPL-3.0-or-later
import errno
from unittest.mock import patch
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "py_modules"))
from gfg_plugin.kedavra import install as kedavra_install  # noqa: E402


class FakeSystem:
    """Stands in for ldd, findmnt, systemctl and setcap."""

    def __init__(self):
        self.calls = []
        self.missing = []
        self.mounted = False
        self.version_rc = 0
        self.enabled = False

    def __call__(self, argv, timeout=20, **kw):
        self.calls.append(argv)
        cmd = Path(argv[0]).name
        if cmd == kedavra_install.LOADER and "--list" in argv:
            return 0, "".join(f"\t{m} => not found\n" for m in self.missing) + "\tlibc.so.6 => /usr/lib/libc.so.6\n"
        if cmd == "findmnt":
            return (0, "/dev/x[/var/lib/kedavra/runtime/bin/gamescope]\n") if self.mounted else (1, "")
        if cmd == "systemctl":
            if argv[1] == "enable":
                self.enabled = True
            if argv[1] == "disable":
                self.enabled = False
            if argv[1] == "is-enabled":
                return 0, "enabled\n" if self.enabled else "disabled\n"
            return 0, ""
        if cmd == kedavra_install.LOADER and "--version" in argv:
            return self.version_rc, "gamescope version kedavra\n"
        if cmd == "cat":
            try:
                return 0, Path(argv[1]).read_text()
            except OSError as e:
                return 1, str(e)
        return 0, ""


class InstallerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.root = self.tmp / "root"
        plugin = self.tmp / "plugin"
        for d in ("runtime/bin", "runtime/lib"):
            (plugin / d).mkdir(parents=True)
        (plugin / "runtime/bin/gamescope").write_text("binary")
        (plugin / "runtime/bin/gamescopectl").write_text("binary")
        (plugin / "runtime/lib" / kedavra_install.LOADER).write_text("loader")
        (plugin / "runtime/VERSION").write_text("kedavra-test\n")
        (self.root / "usr/bin").mkdir(parents=True)
        (self.root / "usr/bin/gamescope").write_text("stock")
        (self.root / "etc").mkdir()
        (self.root / "etc/os-release").write_text('ID=steamos\nPRETTY_NAME="SteamOS"\nVERSION_ID=3.7\n')
        (self.root / "proc").mkdir()
        self.sys = FakeSystem()
        self.inst = kedavra_install.Installer(plugin, self.tmp / "home", root=self.root, run=self.sys)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_install_writes_unit_and_runtime(self):
        r = self.inst.install()
        self.assertTrue(r["needs_reboot"])
        self.assertTrue((self.root / "var/lib/kedavra/runtime/bin/gamescope").exists())
        self.assertEqual(self.inst.installed_version(), "kedavra-test")
        unit = (self.root / "etc/systemd/system" / kedavra_install.UNIT_NAME).read_text()
        self.assertIn("Before=display-manager.service", unit)
        self.assertTrue(self.sys.enabled)
        self.assertTrue(any(c[0] == "setcap" for c in self.sys.calls))
        # The stock binary is never touched.
        self.assertEqual((self.root / "usr/bin/gamescope").read_text(), "stock")

    def test_install_refuses_missing_libraries(self):
        self.sys.missing = ["libstdc++.so.6"]
        with self.assertRaises(RuntimeError) as e:
            self.inst.install()
        self.assertIn("libstdc++", str(e.exception))
        self.assertFalse((self.root / "var/lib/kedavra/runtime").exists())
        self.assertFalse(self.sys.enabled)

    def test_install_checks_with_bundled_loader(self):
        self.inst.install()
        lists = [c for c in self.sys.calls if "--list" in c]
        self.assertTrue(lists and all(Path(c[0]).name == kedavra_install.LOADER for c in lists))
        self.assertFalse(any(Path(c[0]).name == "ldd" for c in self.sys.calls))
        boot = (self.root / "var/lib/kedavra/boot.sh").read_text()
        self.assertIn("runtime/lib/" + kedavra_install.LOADER, boot)
        self.assertNotIn("ldd \"$BIN\"", boot)

    def test_old_bundle_without_loader_is_refused(self):
        (self.inst.bundle / "lib" / kedavra_install.LOADER).unlink()
        with self.assertRaises(RuntimeError) as e:
            self.inst.install()
        self.assertIn(kedavra_install.LOADER, str(e.exception))

    def test_install_refuses_broken_binary(self):
        self.sys.version_rc = 1
        with self.assertRaises(RuntimeError):
            self.inst.install()
        self.assertFalse(self.sys.enabled)

    def test_upgrade_preserves_previous_runtime_on_staging_failure(self):
        self.inst.install()
        (self.inst.bundle / "VERSION").write_text("candidate\n")
        original_run = self.inst.run
        self.inst.run = lambda argv, **kw: (1, "denied") if argv[0] == "setcap" else original_run(argv, **kw)
        with self.assertRaisesRegex(RuntimeError, "setcap"):
            self.inst.install()
        self.assertEqual(self.inst.installed_version(), "kedavra-test")
        self.inst.run = original_run
        self.inst.install()
        self.assertEqual(self.inst.installed_version(), "candidate")
        self.assertFalse((self.inst.var / "runtime.new").exists())

    def test_failed_activation_restores_installed_runtime_and_scripts(self):
        self.inst.install()
        self.inst.boot.write_text("original")
        (self.inst.bundle / "VERSION").write_text("candidate")
        self.inst.run = lambda args, **kw: (1, "denied") if args[:2]==["systemctl","enable"] else self.sys(args, **kw)
        with self.assertRaisesRegex(RuntimeError, "systemctl enable"):
            self.inst.install()
        self.assertEqual(self.inst.installed_version(), "kedavra-test")
        self.assertEqual(self.inst.boot.read_text(), "original")
        self.assertFalse((self.inst.var/"runtime.new").exists())
        self.inst.run = self.sys
        self.inst.install()
        self.assertEqual(self.inst.installed_version(), "candidate")

    def test_atomic_exchange_failure_cleans_unused_stage(self):
        self.inst.install()
        (self.inst.bundle / "VERSION").write_text("candidate")
        with patch.object(self.inst,"_exchange_runtime",side_effect=OSError("exchange failed")):
            with self.assertRaisesRegex(OSError,"exchange failed"):
                self.inst.install()
        self.assertEqual(self.inst.installed_version(),"kedavra-test")
        self.assertFalse((self.inst.var/"runtime.new").exists())
        self.inst.install()
        self.assertEqual(self.inst.installed_version(),"candidate")

    def test_low_space_upgrade_reuses_only_identical_installed_libraries(self):
        lib = self.inst.bundle / "lib"
        (lib / "changed").write_bytes(b"old")
        self.inst.install()
        loader = self.inst.runtime / "lib" / kedavra_install.LOADER
        inode = loader.stat().st_ino
        (lib / "changed").write_bytes(b"new")
        stale = self.inst.var / "runtime.new"
        stale.mkdir()
        (stale / "leftover").write_bytes(b"incomplete")
        self.inst.install()
        self.assertEqual(inode, loader.stat().st_ino)
        self.assertEqual((self.inst.runtime / "lib/changed").read_bytes(), b"new")
        self.assertFalse(stale.exists())

    def test_upgrade_with_11_mib_leaves_licenses_in_plugin_only(self):
        self.inst.install()
        share = self.inst.bundle / "share"
        notice = share / "licenses/arch/COPYING"
        notice.parent.mkdir(parents=True)
        with notice.open("wb") as f:
            f.truncate(4 * 1024**2)
        (share / "libraries.txt").write_text("manifest")
        with (self.inst.bundle / "bin/gamescope").open("wb") as f:
            f.truncate(9 * 1024**2)
        (self.inst.bundle / "VERSION").write_text("candidate")
        fs = SimpleNamespace(f_frsize=4096, f_bavail=11 * 256)
        with patch.object(os, "statvfs", return_value=fs):
            self.inst.install()
        self.assertEqual(self.inst.installed_version(), "candidate")
        self.assertEqual(notice.stat().st_size, 4 * 1024**2)
        self.assertFalse((self.inst.runtime / "share/licenses").exists())
        self.assertEqual((self.inst.runtime / "share/libraries.txt").read_text(), "manifest")

    def test_preflight_still_rejects_insufficient_space_before_switch(self):
        self.inst.install()
        (self.inst.bundle / "VERSION").write_text("candidate")
        with (self.inst.bundle / "bin/gamescope").open("wb") as f:
            f.truncate(11 * 1024**2)
        fs = SimpleNamespace(f_frsize=4096, f_bavail=11 * 256)
        with patch.object(os, "statvfs", return_value=fs):
            with self.assertRaisesRegex(RuntimeError, "need 12 MiB, available 11 MiB"):
                self.inst.install()
        self.assertEqual(self.inst.installed_version(), "kedavra-test")
        self.assertEqual((self.inst.runtime / "bin/gamescope").read_text(), "binary")
        self.assertFalse((self.inst.var / "runtime.new").exists())

    def test_enospc_during_copy_preserves_previous_and_cleans_stage(self):
        self.inst.install()
        (self.inst.bundle / "VERSION").write_text("update")
        with patch.object(shutil, "copy2", side_effect=OSError(errno.ENOSPC, "full")):
            with self.assertRaisesRegex(RuntimeError, "No free blocks or inodes"):
                self.inst.install()
        self.assertEqual(self.inst.installed_version(), "kedavra-test")
        self.assertFalse((self.inst.var / "runtime.new").exists())
        self.inst.install()
        self.assertEqual(self.inst.installed_version(), "update")

    def test_preflight_exception_preserves_runtime_and_cleans_stage(self):
        self.inst.install()
        (self.inst.bundle / "VERSION").write_text("candidate")
        with patch.object(self.inst, "_missing_libs", side_effect=OSError(errno.EIO, "read error")):
            with self.assertRaises(OSError):
                self.inst.install()
        self.assertEqual(self.inst.installed_version(), "kedavra-test")
        self.assertFalse((self.inst.var / "runtime.new").exists())
        self.inst.install()
        self.assertEqual(self.inst.installed_version(), "candidate")

    def _previous_pro(self):
        (self.inst.bundle / "VERSION").write_text("kedavra-4.1.0-Pro")
        self.inst.install()
        self.inst.previous_limits.parent.mkdir(parents=True, exist_ok=True)
        self.inst.previous_limits.write_text(kedavra_install.LEGACY_LIMITS)
        self.inst.previous_limits.chmod(0o640)
        self.inst.previous_profile.parent.mkdir(parents=True, exist_ok=True)
        self.inst.previous_profile.write_text("/proc/sys/vm/swappiness\\t60\\n")
        self.sys.mounted = True
        (self.inst.bundle / "VERSION").write_text("kedavra-4.1.0-Lite.2")

    def test_replace_mounted_pro_in_one_install(self):
        self._previous_pro()
        self.sys.calls.clear()
        result = self.inst.install()
        self.assertTrue(result["replaced_previous"])
        self.assertTrue(result["needs_reboot"])
        self.assertEqual(self.inst.installed_version(), "kedavra-4.1.0-Lite.2")
        self.assertFalse(self.inst.previous_limits.exists())
        self.assertTrue(self.inst.previous_profile.exists())
        self.assertNotIn("profile.sh", self.inst.unit.read_text())
        self.assertFalse(any(c[0] in ("umount", "mount") for c in self.sys.calls))
        self.assertTrue(self.sys.enabled)

    def test_replace_pro_preflight_failure_keeps_previous(self):
        self._previous_pro()
        self.sys.version_rc = 1
        with self.assertRaises(RuntimeError):
            self.inst.install()
        self.assertEqual(self.inst.installed_version(), "kedavra-4.1.0-Pro")
        self.assertEqual(self.inst.previous_limits.read_text(), kedavra_install.LEGACY_LIMITS)
        self.assertTrue(self.sys.enabled)

    def test_replace_pro_activation_failure_restores_limits_and_runtime(self):
        self._previous_pro()
        original_unit = self.inst.unit.read_bytes()
        self.inst.run = lambda args, **kw: (1, "denied") if args[:2]==["systemctl","enable"] else self.sys(args, **kw)
        with self.assertRaisesRegex(RuntimeError, "systemctl enable"):
            self.inst.install()
        self.assertEqual(self.inst.installed_version(), "kedavra-4.1.0-Pro")
        self.assertEqual(self.inst.unit.read_bytes(), original_unit)
        self.assertEqual(self.inst.previous_limits.read_text(), kedavra_install.LEGACY_LIMITS)
        self.assertEqual(self.inst.previous_limits.stat().st_mode & 0o777, 0o640)

    def test_custom_memlock_not_deleted(self):
        self._previous_pro()
        self.inst.previous_limits.write_text("custom configuration")
        with self.assertRaisesRegex(RuntimeError, "custom contents"):
            self.inst.install()
        self.assertEqual(self.inst.previous_limits.read_text(), "custom configuration")
        self.assertEqual(self.inst.installed_version(), "kedavra-4.1.0-Pro")

    def test_uninstall(self):
        self.inst.install()
        self.sys.mounted = True
        r = self.inst.uninstall()
        self.assertTrue(r["needs_reboot"])
        self.assertFalse(self.sys.enabled)
        self.assertTrue((self.root / "var/lib/kedavra/state/disabled").exists())

    def test_healthy_only_with_fresh_status(self):
        self.inst.install()
        state = self.root / "var/lib/kedavra/state"
        (state / "trial").touch()
        self.assertFalse(self.inst.mark_healthy())
        st = self.root / "run/user/1000/kedavra-status.json"
        st.parent.mkdir(parents=True)
        st.write_text('{"lite_capable": true}')
        self.assertFalse(self.inst.mark_healthy())  # status alone is not proof of the mount
        self.inst.target.unlink()
        os.link(self.inst.runtime / "bin/gamescope", self.inst.target)
        st.write_text("{}")
        self.assertFalse(self.inst.mark_healthy())  # a previous/non-Lite status is not proof
        st.write_text('{"lite_capable": true}')
        self.assertTrue(self.inst.mark_healthy())
        self.assertTrue((state / "healthy").exists())
        os.utime(st, (time.time() - 60, time.time() - 60))
        (state / "healthy").unlink()
        self.assertFalse(self.inst.mark_healthy())

    def test_eclipse_upgrade_recognizes_both_stable_and_beta(self):
        for old in ("kedavra-1.0.2", "kedavra-2.0.0-beta.1", "kedavra-2.0.0-beta.2", "kedavra-2.0.0-beta.3", "kedavra-2.0.0-beta.4", "kedavra-2.0.0", "kedavra-2.0.1-test.1", "kedavra-3.0.0", "kedavra-3.0.1-test.1", "kedavra-3.0.1-test.2", "kedavra-3.0.1-test.3", "kedavra-3.0.0-interp.1","kedavra-3.0.0-interp.2","kedavra-3.0.0-direct.1"):
            with self.subTest(old=old):
                (self.inst.bundle / "VERSION").write_text(old)
                self.inst.install()
                (self.inst.bundle / "VERSION").write_text("kedavra-3.0.0+direct")
                result = self.inst.install()
                self.assertFalse(result["replaced_previous"])
                self.assertEqual(self.inst.installed_version(), "kedavra-3.0.0+direct")
                self.assertEqual(self.inst.target.read_text(), "stock")

    def test_previous_beta_with_same_protocol_does_not_confirm_upgrade(self):
        version = self.inst.bundle / "VERSION"
        version.write_text("kedavra-2.0.0-beta.4")
        self.inst.install()
        self.inst.target.unlink()
        os.link(self.inst.runtime / "bin/gamescope", self.inst.target)
        (self.inst.state / "trial").touch()
        st = self.inst.status_file
        st.parent.mkdir(parents=True, exist_ok=True)
        st.write_text('{"lite_capable":true,"predictive_version":13,"interpolation_only":true,"predictive":false,"pulse_turns":0}')
        version.write_text("kedavra-3.0.0+direct")
        self.assertFalse(self.inst.mark_healthy())
        self.inst.install()
        (self.inst.state / "trial").touch()
        st.touch()
        self.assertFalse(self.inst.mark_healthy())  # Previous binary still mounted
        self.inst.target.unlink()
        os.link(self.inst.runtime / "bin/gamescope", self.inst.target)
        st.touch()
        self.assertTrue(self.inst.mark_healthy())

    def test_eclipse_does_not_confirm_a_previous_engine(self):
        (self.inst.bundle / "VERSION").write_text("kedavra-3.0.0+direct")
        self.inst.install()
        (self.inst.state / "trial").touch()
        self.inst.target.unlink()
        os.link(self.inst.runtime / "bin/gamescope", self.inst.target)
        st = self.inst.status_file
        st.parent.mkdir(parents=True, exist_ok=True)
        st.write_text('{"lite_capable":true,"predictive_version":5}')
        self.assertFalse(self.inst.mark_healthy())
        st.write_text('{"lite_capable":true,"predictive_version":6,"input_assist":false}')
        self.assertFalse(self.inst.mark_healthy())
        st.write_text('{"lite_capable":true,"predictive_version":7,"pulse_turns":0}')
        self.assertFalse(self.inst.mark_healthy())
        st.write_text('{"lite_capable":true,"predictive_version":8,"pulse_turns":0}')
        self.assertFalse(self.inst.mark_healthy())
        st.write_text('{"lite_capable":true,"predictive_version":9,"pulse_turns":0}')
        self.assertFalse(self.inst.mark_healthy())
        st.write_text('{"lite_capable":true,"predictive_version":10,"pulse_turns":0}')
        self.assertFalse(self.inst.mark_healthy())
        st.write_text('{"lite_capable":true,"predictive_version":13,"pulse_turns":0,"predictive":true}')
        self.assertFalse(self.inst.mark_healthy())
        st.write_text('{"lite_capable":true,"predictive_version":13,"interpolation_only":true,"predictive":false,"pulse_turns":false}')
        self.assertFalse(self.inst.mark_healthy())
        st.write_text('{"lite_capable":true,"predictive_version":13,"interpolation_only":true,"predictive":false,"pulse_turns":0}')
        self.assertTrue(self.inst.mark_healthy())

    def test_runtime_identity_after_atomic_switch(self):
        self._previous_pro()
        self.inst.target.unlink()
        os.link(self.inst.runtime / "bin/gamescope", self.inst.target)
        self.assertTrue(self.inst._mounted_ours())
        self.inst.install()
        self.assertFalse(self.inst._mounted_ours())  # old inode remains mounted
        self.inst.target.unlink()
        os.link(self.inst.runtime / "bin/gamescope", self.inst.target)
        self.assertTrue(self.inst._mounted_ours())

    def test_boot_script_rolls_back_unhealthy_boot(self):
        self.inst.install()
        script = (self.root / "var/lib/kedavra/boot.sh").read_text()
        state = self.root / "var/lib/kedavra/state"
        # Run the real boot script with stub ldd/findmnt/mount on PATH.
        stub = self.tmp / "stub"
        stub.mkdir()
        log = self.tmp / "mounts"
        for name, body in (("findmnt", "exit 1"), ("mount", f'echo "$@" >> {log}')):
            p = stub / name
            p.write_text(f"#!/bin/sh\n{body}\n")
            p.chmod(0o755)
        binary = self.root / "var/lib/kedavra/runtime/bin/gamescope"
        binary.write_text("#!/bin/sh\necho version\n")
        binary.chmod(0o755)
        loader = self.root / "var/lib/kedavra/runtime/lib" / kedavra_install.LOADER
        loader.write_text("#!/bin/sh\necho ok\n")
        loader.chmod(0o755)
        env = dict(os.environ, PATH=f"{stub}:{os.environ['PATH']}")
        script = script.replace("/usr/bin/gamescope", str(self.root / "usr/bin/gamescope"))
        boot = self.tmp / "boot.sh"
        boot.write_text(script)

        subprocess.run(["sh", str(boot)], env=env, check=True)  # boot 1: mounts, trial
        self.assertTrue((state / "trial").exists())
        self.assertEqual(len(log.read_text().splitlines()), 1)
        subprocess.run(["sh", str(boot)], env=env, check=True)  # boot 2: never healthy -> rollback
        self.assertTrue((state / "disabled").exists())
        self.assertTrue((state / "auto_rollback").exists())
        self.assertEqual(len(log.read_text().splitlines()), 1)


if __name__ == "__main__":
    unittest.main()
