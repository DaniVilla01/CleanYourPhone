import importlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from adb_controller import ADBController, ADBError  # noqa: E402
from backup_manager import BackupManager  # noqa: E402


def fake_run(outputs, returncode=0, raises=None):
    """Builds a subprocess.run replacement that replies per-command in order."""
    calls = []
    queue = list(outputs)

    def _run(cmd, **kwargs):
        calls.append(cmd)
        if raises:
            raise raises
        out = queue.pop(0) if queue else ""
        if isinstance(out, tuple):
            out, rc = out
        else:
            rc = returncode
        return subprocess.CompletedProcess(cmd, rc, stdout=out, stderr="")

    return _run, calls


class TestADBController(unittest.TestCase):
    def test_no_devices_header_only_is_disconnected(self):
        run, _ = fake_run(["List of devices attached\n\n"])
        with mock.patch("subprocess.run", run):
            self.assertFalse(ADBController().check_connection())

    def test_unauthorized_and_offline_are_not_connected(self):
        run, _ = fake_run(["List of devices attached\nABC\tunauthorized\nDEF\toffline\n"])
        with mock.patch("subprocess.run", run):
            self.assertFalse(ADBController().check_connection())

    def test_authorized_device_selected(self):
        run, _ = fake_run(["List of devices attached\nABC\tdevice\n"])
        ctrl = ADBController()
        with mock.patch("subprocess.run", run):
            self.assertTrue(ctrl.check_connection())
        self.assertEqual(ctrl.device_id, "ABC")

    def test_adb_missing_raises(self):
        run, _ = fake_run([], raises=FileNotFoundError("adb"))
        with mock.patch("subprocess.run", run):
            with self.assertRaises(ADBError):
                ADBController().check_connection()

    def test_disable_package_success_and_failure(self):
        run, calls = fake_run([
            "Package com.x new state: disabled-user\n",
            "Failure [not installed for 0]\n",
        ])
        with mock.patch("subprocess.run", run):
            ctrl = ADBController()
            self.assertTrue(ctrl.disable_package("com.x"))
            self.assertFalse(ctrl.disable_package("com.y"))
        self.assertEqual(calls[0], ["adb", "shell", "pm", "disable-user", "--user", "0", "com.x"])

    def test_disable_package_nonzero_exit_is_failure(self):
        run, _ = fake_run([("error: device offline", 1)])
        with mock.patch("subprocess.run", run):
            self.assertFalse(ADBController().disable_package("com.x"))

    def test_enable_package(self):
        run, _ = fake_run(["Package com.x new state: enabled\n"])
        with mock.patch("subprocess.run", run):
            self.assertTrue(ADBController().enable_package("com.x"))


class FakeController:
    def __init__(self, disabled=None):
        self.device_id = "TEST"
        self.disabled = list(disabled or [])
        self.enabled = []

    def get_installed_packages(self):
        return ["com.a", "com.b"]

    def backup_disabled_packages(self, path):
        with open(path, "w") as f:
            json.dump(self.disabled, f)
        return list(self.disabled)

    def enable_package(self, pkg):
        self.enabled.append(pkg)
        return True


class TestBackupManager(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ctrl = FakeController(disabled=["com.previously.disabled"])
        self.bm = BackupManager(self.ctrl, backup_dir=self.tmp.name)

    def test_snapshot_contains_expected_structure(self):
        path = self.bm.create_system_snapshot("snap.json")
        with open(path) as f:
            data = json.load(f)
        self.assertEqual(data["total_packages"], 2)
        self.assertEqual(data["disabled_packages"], ["com.previously.disabled"])
        self.assertEqual(data["installed_packages"], ["com.a", "com.b"])
        self.assertIn("created_at", data)
        self.assertTrue(os.path.exists(os.path.join(self.tmp.name, "latest.json")))

    def test_snapshot_name_is_sanitized(self):
        path = self.bm.create_system_snapshot("../../evil name.json")
        self.assertEqual(os.path.dirname(path), self.tmp.name)

    def test_restore_from_snapshot_reenables_packages(self):
        path = self.bm.create_system_snapshot("snap.json")
        restored = self.bm.restore_from_snapshot(path)
        self.assertEqual(restored, 1)
        self.assertEqual(self.ctrl.enabled, ["com.previously.disabled"])

    def test_restore_tolerates_plain_list(self):
        path = os.path.join(self.tmp.name, "list.json")
        with open(path, "w") as f:
            json.dump(["com.x"], f)
        self.assertEqual(self.bm.restore_from_snapshot(path), 1)

    def test_record_changes_and_restore_last(self):
        self.bm.record_changes(["com.a", "com.b"])
        self.bm.record_changes(["com.c"])  # merged
        restored = self.bm.restore_last()
        self.assertEqual(restored, 3)
        self.assertEqual(set(self.ctrl.enabled), {"com.a", "com.b", "com.c"})
        # changelog removed after restore -> nothing left to undo
        self.assertEqual(self.bm.restore_last(), 0)

    def test_restore_last_without_backups(self):
        self.assertEqual(self.bm.restore_last(), 0)


class TestExecuteCleanProfileSelection(unittest.TestCase):
    def test_global_profile_applied_on_unknown_brand(self):
        import execute_clean

        app = execute_clean.CleanYourPhone()
        app.brand = "global"
        app.device_id = "TEST"
        disabled = []

        class Stub:
            device_id = "TEST"

            def get_disabled_packages(self):
                return []

            def disable_package(self, pkg):
                disabled.append(pkg)
                return True

        app.controller = Stub()
        with tempfile.TemporaryDirectory() as tmp:
            backup = os.path.join(tmp, "system_backup.json")
            with mock.patch.object(execute_clean, "BACKUP_FILE", backup):
                with open(backup, "w") as f:
                    json.dump({"disabled_packages": []}, f)
                result = app.debloat()
                with open(backup) as f:
                    data = json.load(f)

        self.assertIn("com.google.android.googlesearch", disabled)
        self.assertNotIn("com.google.android.gms", disabled)  # high risk skipped
        self.assertIn("com.google.android.googlesearch", result)
        self.assertIn("com.google.android.googlesearch", data["disabled_by_tool"])


if __name__ == "__main__":
    unittest.main()


class TestDebloatList(unittest.TestCase):
    def test_load_real_list_is_valid(self):
        from debloat import load_debloat_list

        data = load_debloat_list(os.path.join(ROOT, "debloat_list.json"))
        self.assertIn("global", data)

    def test_validation_rejects_bad_schema(self):
        from debloat import DebloatListError, validate_debloat_list

        bad_cases = [
            [],
            {},
            {"x": {"packages": "nope"}},
            {"x": {"packages": [{"name": "no id"}]}},
            {"x": {"packages": [{"id": "a", "risk": "extreme"}]}},
            {"x": {"packages": [{"id": "a"}, {"id": "a"}]}},
        ]
        for bad in bad_cases:
            with self.assertRaises(DebloatListError):
                validate_debloat_list(bad)

    def test_select_packages_skips_high_risk_and_dedupes(self):
        from debloat import select_packages

        data = {
            "global": {"packages": [
                {"id": "gms", "risk": "high"},
                {"id": "shared", "risk": "low"},
            ]},
            "xiaomi": {"packages": [
                {"id": "shared", "risk": "low"},
                {"id": "miui", "risk": "low"},
            ]},
        }
        ids = [p["id"] for p in select_packages(data, "xiaomi")]
        self.assertEqual(ids, ["shared", "miui"])
        self.assertEqual([p["id"] for p in select_packages(data, "unknown")], ["shared"])
        all_ids = [p["id"] for p in select_packages(data, "xiaomi", include_high=True)]
        self.assertIn("gms", all_ids)


class TestDryRunAndSkipAlreadyDisabled(unittest.TestCase):
    def _app(self, disabled):
        import execute_clean

        app = execute_clean.CleanYourPhone()
        app.brand = "xiaomi"
        app.device_id = "TEST"
        disabled_calls = []

        class Stub:
            device_id = "TEST"

            def get_disabled_packages(self_inner):
                return list(disabled)

            def disable_package(self_inner, pkg):
                disabled_calls.append(pkg)
                return True

            def enable_package(self_inner, pkg):
                return True

        app.controller = Stub()
        return app, disabled_calls

    def test_dry_run_touches_nothing(self):
        app, calls = self._app(disabled=[])
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch("execute_clean.BACKUP_FILE", os.path.join(tmp, "b.json")):
                result = app.debloat(dry_run=True)
        self.assertEqual(result, [])
        self.assertEqual(calls, [])

    def test_already_disabled_are_skipped(self):
        app, calls = self._app(disabled=["com.miui.analytics"])
        with tempfile.TemporaryDirectory() as tmp:
            backup = os.path.join(tmp, "b.json")
            with mock.patch("execute_clean.BACKUP_FILE", backup):
                result = app.debloat()
                with open(backup) as f:
                    data = json.load(f)
        self.assertNotIn("com.miui.analytics", calls)
        self.assertNotIn("com.miui.analytics", result)
        self.assertIn("com.miui.msa.global", calls)
        self.assertEqual(set(data["disabled_by_tool"]), set(result))


class TestBackupDirEnv(unittest.TestCase):
    def test_env_var_overrides_default_backup_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, {"CYP_BACKUP_DIR": tmp}):
                bm = BackupManager(FakeController())
                self.assertEqual(bm.backup_dir, tmp)
