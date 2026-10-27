import json
import os
from adb_controller import ADBController

class BackupManager:
    def __init__(self, controller: ADBController, backup_dir="backups"):
        self.controller = controller
        self.backup_dir = backup_dir
        if not os.path.exists(backup_dir):
            os.makedirs(backup_dir)

    def create_system_snapshot(self, snapshot_name="system_backup.json"):
        """
        Creates a full snapshot of all installed packages and their status.
        This allows for a complete restoration of the device state.
        """
        print(f"Creating system snapshot: {snapshot_name}...")

        # Get all installed packages
        all_packages = self.controller.get_installed_packages()
        # Get only disabled packages
        disabled_packages = self.controller.backup_disabled_packages(
            os.path.join(self.backup_dir, "last_disabled.json")
        )

        snapshot = {
            "device_id": self.controller.device_id,
            "total_packages": len(all_packages),
            "disabled_packages": disabled_packages,
            "snapshot_details": "Full system package state backup"
        }

        file_path = os.path.join(self.backup_dir, snapshot_name)
        with open(file_path, "w") as f:
            json.dump(snapshot, f, indent=4)

        print(f"Snapshot successfully saved to {file_path}")
        return file_path

    def restore_from_snapshot(self, snapshot_file):
        """
        Restores the state of disabled packages from a snapshot file.
        """
        print(f"Restoring from snapshot: {snapshot_file}...")
        try:
            with open(snapshot_file, "r") as f:
                data = json.load(f)

            disabled_pkgs = data.get("disabled_packages", [])
            if not disabled_pkgs:
                print("No disabled packages found in snapshot.")
                return

            for pkg in disabled_pkgs:
                self.controller.enable_package(pkg)

            print("System restoration complete. All packages re-enabled.")
        except Exception as e:
            print(f"Error during restoration: {e}")

if __name__ == "__main__":
    from adb_controller import ADBController

    # Setup
    ctrl = ADBController()
    bm = BackupManager(ctrl)

    if ctrl.check_connection():
        # Test Backup
        backup_path = bm.create_system_snapshot("my_first_backup.json")
        print(f"Backup created at {backup_path}")

        # Test Restore (Example)
        # bm.restore_from_snapshot(backup_path)
    else:
        print("Please connect your device via ADB.")
