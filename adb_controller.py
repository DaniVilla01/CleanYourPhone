import json
import subprocess


class ADBError(RuntimeError):
    """Raised when ADB is missing or fails unexpectedly."""


class ADBController:
    def __init__(self, device_id=None, adb_path="adb", timeout=30):
        self.device_id = device_id
        self.adb_path = adb_path
        self.timeout = timeout

    def _run_command(self, command, check=True):
        """Executes an ADB command and returns its stdout, or None on failure."""
        adb_cmd = [self.adb_path]
        if self.device_id:
            adb_cmd.extend(["-s", self.device_id])
        adb_cmd.extend(command)

        try:
            result = subprocess.run(
                adb_cmd,
                capture_output=True,
                text=True,
                timeout=self.timeout,
            )
        except FileNotFoundError as e:
            raise ADBError(
                "ADB executable not found. Install Android platform-tools and "
                "make sure 'adb' is in your PATH."
            ) from e
        except subprocess.TimeoutExpired:
            print(f"Timed out executing: {' '.join(adb_cmd)}")
            return None

        if check and result.returncode != 0:
            print(
                f"Error executing command {' '.join(adb_cmd)}: "
                f"{result.stderr.strip() or result.stdout.strip()}"
            )
            return None

        return result.stdout.strip()

    def list_devices(self):
        """Returns the IDs of devices that are online and authorized."""
        output = self._run_command(["devices"], check=False)
        if not output:
            return []
        devices = []
        for line in output.splitlines()[1:]:  # skip "List of devices attached"
            line = line.strip()
            if not line:
                continue
            parts = line.split()
            # 'serial\tdevice' (authorized) / 'serial\tunauthorized' / 'serial\toffline'
            if len(parts) >= 2 and parts[1] == "device":
                devices.append(parts[0])
        return devices

    def check_connection(self):
        """Checks if at least one authorized device is connected.

        If no device_id was set explicitly, the first online device is selected.
        """
        devices = self.list_devices()
        if not devices:
            return False
        if self.device_id is None:
            self.device_id = devices[0]
        elif self.device_id not in devices:
            return False
        return True

    def detect_brand(self):
        """Returns the normalized brand profile for the connected device."""
        raw = self._run_command(["shell", "getprop", "ro.product.brand"]) or ""
        raw = raw.lower()
        if "samsung" in raw:
            return "samsung"
        if any(k in raw for k in ("xiaomi", "redmi", "poco")):
            return "xiaomi"
        if any(k in raw for k in ("google", "pixel")):
            return "google"
        return "global"

    def get_installed_packages(self):
        """Returns a list of all installed packages on the device."""
        output = self._run_command(["shell", "pm list packages"])
        if output:
            # Packages are returned as 'package:com.example.app'
            return self._parse_package_list(output)
        return []

    def disable_package(self, package_name):
        """Disables a package for the current user (user 0).

        Returns True only if Android confirmed the new state.
        """
        print(f"Disabling {package_name}...")
        output = self._run_command(["shell", "pm", "disable-user", "--user", "0", package_name])
        if not output:
            return False
        if "new state: disabled" in output.lower():
            return True
        print(f"Could not disable {package_name}: {output}")
        return False

    def enable_package(self, package_name):
        """Enables a previously disabled package. Returns True on success."""
        print(f"Enabling {package_name}...")
        output = self._run_command(["shell", "pm", "enable", package_name])
        if not output:
            return False
        if "new state: enabled" in output.lower():
            return True
        print(f"Could not enable {package_name}: {output}")
        return False

    @staticmethod
    def _parse_package_list(output):
        return [
            line.replace("package:", "").strip()
            for line in output.splitlines()
            if line.strip()
        ]

    def get_disabled_packages(self):
        """Returns the list of currently disabled packages on the device."""
        output = self._run_command(["shell", "pm", "list", "packages", "-d"])
        if output is None:
            return []
        return self._parse_package_list(output)

    def backup_disabled_packages(self, backup_file="disabled_packages.json"):
        """Saves a list of currently disabled packages to a file."""
        output = self._run_command(["shell", "pm", "list", "packages", "-d"])
        if output is not None:
            packages = self._parse_package_list(output)
            with open(backup_file, "w", encoding="utf-8") as f:
                json.dump(packages, f, indent=2)
            print(f"Backup saved to {backup_file}")
            return packages
        return []

    def restore_packages(self, backup_file="disabled_packages.json"):
        """Re-enables every package listed in a backup file."""
        try:
            with open(backup_file, "r", encoding="utf-8") as f:
                packages = json.load(f)
        except FileNotFoundError:
            print("Backup file not found.")
            return 0
        except (json.JSONDecodeError, OSError) as e:
            print(f"Could not read backup file: {e}")
            return 0

        restored = 0
        for pkg in packages:
            if self.enable_package(pkg):
                restored += 1
        print(f"Restoration complete. {restored}/{len(packages)} packages re-enabled.")
        return restored


if __name__ == "__main__":
    controller = ADBController()
    if controller.check_connection():
        print(f"Device connected: {controller.device_id}")
        pkgs = controller.get_installed_packages()
        print(f"Found {len(pkgs)} packages.")
    else:
        print("No device connected. Please enable ADB debugging.")
