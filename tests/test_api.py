"""API-level tests for main.py using a fully mocked ADB layer."""

import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

try:
    from fastapi.testclient import TestClient
except ImportError:  # pragma: no cover - fastapi is optional for core tests
    TestClient = None


@unittest.skipIf(TestClient is None, "fastapi/httpx not installed")
class TestAPI(unittest.TestCase):
    def setUp(self):
        self.device_disabled = ["com.miui.analytics"]

        def fake_run(cmd, **kwargs):
            joined = " ".join(cmd)
            if "devices" in joined:
                out = "List of devices attached\nDEV1\tdevice\n"
            elif "list packages -d" in joined:
                out = "".join(f"package:{p}\n" for p in self.device_disabled)
            elif "list packages" in joined:
                out = "package:com.google.android.googlesearch\npackage:com.miui.analytics\n"
            elif "ro.product.brand" in joined:
                out = "Xiaomi\n"
            elif "disable-user" in joined:
                pkg = cmd[-1]
                self.device_disabled.append(pkg)
                out = f"Package {pkg} new state: disabled-user\n"
            elif "pm enable" in joined:
                pkg = cmd[-1]
                if pkg in self.device_disabled:
                    self.device_disabled.remove(pkg)
                out = f"Package {pkg} new state: enabled\n"
            else:
                out = "ok\n"
            return subprocess.CompletedProcess(cmd, 0, stdout=out, stderr="")

        self.patchers = [mock.patch("subprocess.run", side_effect=fake_run)]
        import main

        self.main = main
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.patchers.append(mock.patch.object(main.backup_manager, "backup_dir", self.tmp.name))
        for p in self.patchers:
            p.start()
            self.addCleanup(p.stop)
        self.client = TestClient(main.app)

    def test_index_serves_dashboard(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertIn("CleanYourPhone", r.text)

    def test_status_and_brands(self):
        self.assertTrue(self.client.get("/status").json()["connected"])
        ids = [b["id"] for b in self.client.get("/brands").json()["brands"]]
        self.assertIn("xiaomi", ids)

    def test_scan_reports_installed(self):
        data = self.client.get("/scan").json()
        self.assertEqual(data["count"], 2)
        self.assertEqual(data["brand"], "xiaomi")

    def test_invalid_brand_returns_404(self):
        r = self.client.post("/optimize", json={"brand": "../evil"})
        self.assertEqual(r.status_code, 404)

    def test_dry_run_does_not_modify_device(self):
        r = self.client.post("/optimize", json={"brand": "auto", "dry_run": True})
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(data["status"], "dry_run")
        self.assertIn("already_disabled", data)
        self.assertEqual(self.device_disabled, ["com.miui.analytics"])

    def test_optimize_then_restore_roundtrip(self):
        self.device_disabled = []
        r = self.client.post("/optimize", json={"brand": "auto"})
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(data["brand"], "xiaomi")
        self.assertGreater(data["disabled_count"], 0)
        self.assertNotIn("com.google.android.gms", data["disabled_packages"])

        restored = self.client.post("/restore").json()
        self.assertEqual(restored["restored_count"], data["disabled_count"])
        self.assertEqual(self.device_disabled, [])

    def test_optimize_skips_already_disabled(self):
        self.device_disabled = [
            "com.google.android.googlesearch",
            "com.google.android.apps.tachyon",
            "com.google.android.apps.photos",
            "com.miui.analytics",
            "com.miui.msa.global",
            "com.miui.hybrid",
        ]
        data = self.client.post("/optimize", json={"brand": "auto"}).json()
        self.assertEqual(data["disabled_count"], 0)

    def test_api_token_protects_mutations(self):
        with mock.patch.object(self.main, "API_TOKEN", "secret"):
            self.assertEqual(self.client.post("/backup").status_code, 401)
            r = self.client.post("/backup", headers={"Authorization": "Bearer secret"})
            self.assertEqual(r.status_code, 200)
            # Read-only endpoints stay open
            self.assertEqual(self.client.get("/status").status_code, 200)

    def test_device_not_connected(self):
        with mock.patch("subprocess.run", return_value=subprocess.CompletedProcess(
            ["adb"], 0, stdout="List of devices attached\n\n", stderr=""
        )):
            self.assertEqual(self.client.get("/scan").status_code, 400)


if __name__ == "__main__":
    unittest.main()
