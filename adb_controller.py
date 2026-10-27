import subprocess
import json
import sys

class ADBController:
    def __init__(self, device_id=None):
        self.device_id = device_id

    def _run_command(self, command):
        """Executes an ADB command and returns the output."""
        adb_cmd = ["adb"]
        if self.device_id:
            adb_cmd.extend(["-s", self.device_id])

        adb_cmd.extend(command)

        try:
            result = subprocess.run(adb_cmd, capture_output=True, text=True, check=True)
            return result.stdout.strip()
        except subprocess.CalledProcessError as e:
            print(f"Error executing command {' '.join(adb_cmd)}: {e.stderr}")
            return None

    def check_connection(self):
        """Checks if the device is connected."""
        devices = self._run_command(["devices"])
        if devices and len(devices.splitlines()) > 1:
            return True
        return False

    def get_installed_packages(self):
        """Returns a list of all installed packages on the device."""
        output = self._run_command(["shell", "pm list packages"])
        if output:
            # Packages are returned as 'package:com.example.app'
            return [line.replace("package:", "") for line in output.splitlines()]
        return []

    def disable_package(self, package_name):
        """Disables a package for the current user (user 0)."""
        print(f"Disabling {package_name}...")
        return self._run_command(["shell", "pm disable-user --user 0", package_name])

    def enable_package(self, package_name):
        """Enables a previously disabled package."""
        print(f"Enabling {package_name}...")
        return self._run_command(["shell", "pm enable", package_name])

    def backup_disabled_packages(self, backup_file="disabled_packages.json"):
        """Saves a list of currently disabled packages to a file."""
        output = self._run_command(["shell", "pm list packages -d"])
        if output:
            packages = [line.replace("package:", "") for line in output.splitlines()]
            with open(backup_file, "w") as f:
                json.dump(packages, f)
            print(f"Backup saved to {backup_file}")
            return packages
        return []

    def restore_packages(self, backup_file="disabled_packages.json"):
        """Restores packages from a backup file."""
        try:
            with open(backup_file, "r") as f:
                packages = json.load(f)
            for pkg in packages:
                self.enable_package(pkg)
            print("Restoration complete.")
        except FileNotFoundError:
            print("Backup file not found.")

if __name__ == "__main__":
    controller = ADBController()
    if controller.check_connection():
        print("Device connected!")
        # Example: List some packages
        pkgs = controller.get_installed_packages()
        print(f"Found {len(pkgs)} packages.")
    else:
        print("No device connected. Please enable ADB debugging.")
