import json
import os
import re
from datetime import datetime, timezone

from adb_controller import ADBController

LATEST_SNAPSHOT_FILE = "latest.json"


class BackupManager:
    def __init__(self, controller: ADBController, backup_dir=None):
        self.controller = controller
        # Resolve relative to this file so the tool works from any cwd.
        base_dir = os.path.dirname(os.path.abspath(__file__))
        env_dir = os.environ.get("CYP_BACKUP_DIR", "").strip()
        self.backup_dir = backup_dir or env_dir or os.path.join(base_dir, "backups")
        os.makedirs(self.backup_dir, exist_ok=True)

    @staticmethod
    def _safe_name(name):
        """Keeps only a flat, safe file name inside the backup directory."""
        name = os.path.basename(name)
        name = re.sub(r"[^A-Za-z0-9._-]", "_", name)
        if not name or name in (".", ".."):
            name = "snapshot.json"
        return name

    def _snapshot_path(self, filename):
        return os.path.join(self.backup_dir, self._safe_name(filename))

    def _write_snapshot(self, filename, data):
        path = self._snapshot_path(filename)
        tmp_path = path + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        os.replace(tmp_path, path)
        # Point 'latest' at the most recent snapshot for one-click restore.
        latest = os.path.join(self.backup_dir, LATEST_SNAPSHOT_FILE)
        with open(latest + ".tmp", "w", encoding="utf-8") as f:
            json.dump({"snapshot_file": os.path.basename(path)}, f, indent=2)
        os.replace(latest + ".tmp", latest)
        return path

    def create_system_snapshot(self, snapshot_name=None):
        """
        Creates a full snapshot of the device package state.

        Stores both the currently disabled packages and the full installed-package
        list so that a restore can return the device to its previous state.
        """
        if snapshot_name is None:
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            snapshot_name = f"snapshot_{stamp}.json"
        snapshot_name = self._safe_name(snapshot_name)
        print(f"Creating system snapshot: {snapshot_name}...")

        all_packages = self.controller.get_installed_packages()
        disabled_file = os.path.join(self.backup_dir, "last_disabled.json")
        disabled_packages = self.controller.backup_disabled_packages(disabled_file)

        snapshot = {
            "created_at": datetime.now(timezone.utc).isoformat(),
            "device_id": self.controller.device_id,
            "total_packages": len(all_packages),
            "disabled_packages": disabled_packages,
            "installed_packages": all_packages,
            "snapshot_details": "Full system package state backup",
        }

        file_path = self._write_snapshot(snapshot_name, snapshot)
        print(f"Snapshot successfully saved to {file_path}")
        return file_path

    def record_changes(self, disabled_now, snapshot_label="tool_disabled_packages"):
        """
        Persists the packages this tool has just disabled, so they can be
        re-enabled by a later restore. Appends to the running changelog.
        """
        if not disabled_now:
            return None
        path = self._snapshot_path(
            snapshot_label if snapshot_label.endswith(".json") else f"{snapshot_label}.json"
        )
        existing = []
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    existing = json.load(f)
                if not isinstance(existing, list):
                    existing = []
            except (json.JSONDecodeError, OSError):
                existing = []
        merged = sorted(set(existing) | set(disabled_now))
        tmp_path = path + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(merged, f, indent=2)
        os.replace(tmp_path, path)
        return path

    def _load_snapshot(self, snapshot_file):
        with open(snapshot_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            # Tolerate legacy/plain package-list files.
            return {"disabled_packages": data, "installed_packages": []}
        return data

    def _latest_snapshot_file(self):
        latest = os.path.join(self.backup_dir, LATEST_SNAPSHOT_FILE)
        if not os.path.exists(latest):
            return None
        try:
            with open(latest, "r", encoding="utf-8") as f:
                name = json.load(f).get("snapshot_file")
        except (json.JSONDecodeError, OSError):
            return None
        if not name:
            return None
        candidate = self._snapshot_path(name)
        return candidate if os.path.exists(candidate) else None

    def restore_from_snapshot(self, snapshot_file):
        """
        Re-enables every package that was disabled in the given snapshot.
        Returns the number of packages re-enabled.
        """
        print(f"Restoring from snapshot: {snapshot_file}...")
        try:
            data = self._load_snapshot(snapshot_file)
        except (FileNotFoundError, json.JSONDecodeError, OSError) as e:
            raise ValueError(f"Unable to read snapshot {snapshot_file}: {e}") from e

        disabled_pkgs = data.get("disabled_packages") or []
        if not disabled_pkgs:
            print("No disabled packages found in snapshot.")
            return 0

        restored = 0
        for pkg in disabled_pkgs:
            if self.controller.enable_package(pkg):
                restored += 1

        print(f"System restoration complete. {restored}/{len(disabled_pkgs)} packages re-enabled.")
        return restored

    def restore_last(self):
        """
        Re-enables the packages this tool disabled (recorded changelog).
        Falls back to the latest manual/auto snapshot when no changelog exists.
        Returns the number of packages re-enabled.
        """
        changes_file = self._snapshot_path("tool_disabled_packages.json")
        if os.path.exists(changes_file):
            restored = self.restore_from_snapshot(changes_file)
            if restored:
                os.remove(changes_file)
            return restored

        latest = self._latest_snapshot_file()
        if latest:
            return self.restore_from_snapshot(latest)

        print("No backup found to restore from.")
        return 0


if __name__ == "__main__":
    ctrl = ADBController()
    bm = BackupManager(ctrl)

    if ctrl.check_connection():
        backup_path = bm.create_system_snapshot()
        print(f"Backup created at {backup_path}")
    else:
        print("Please connect your device via ADB.")
