# ==============================================================================
# PROJECT: CleanYourPhone (Prompt-Driven Android Debloater)
# DESCRIPTION: System-level optimization tool to be executed via AI agent.
# VERSION: 3.1 (Dry-run, skip already disabled, validated debloat DB)
# ==============================================================================

import json
import os
import sys

from adb_controller import ADBController, ADBError
from debloat import DebloatListError, load_debloat_list, select_packages

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEBLOAT_LIST_PATH = os.path.join(BASE_DIR, "debloat_list.json")
BACKUP_DIR = os.environ.get("CYP_BACKUP_DIR") or os.getcwd()
BACKUP_FILE = os.path.join(BACKUP_DIR, "system_backup.json")


class CleanYourPhone:
    def __init__(self):
        self.controller = ADBController()
        self.device_id = None
        self.brand = "global"

    def run_adb(self, command):
        """Backwards-compatible wrapper; returns output or None on failure."""
        return self.controller._run_command(command, check=False)

    def setup(self):
        print("Verificando conexion con el dispositivo...")
        try:
            connected = self.controller.check_connection()
        except ADBError as e:
            print(f"❌ {e}")
            return False
        if not connected:
            print("❌ Ningun dispositivo detectado. Asegúrate de activar la Depuración USB.")
            return False

        self.device_id = self.controller.device_id
        print(f"✅ Dispositivo detectado: {self.device_id}")

        raw = self.controller._run_command(["shell", "getprop", "ro.product.brand"]) or ""
        self.brand = self.controller.detect_brand()
        print(f"Smartphone detectado: {raw.capitalize() if raw else 'Desconocido'}")
        print(f"Perfil de limpieza asignado: {self.brand}")
        return True

    def backup(self):
        print("Creando respaldo de seguridad...")
        os.makedirs(BACKUP_DIR, exist_ok=True)
        disabled = self.controller._run_command(["shell", "pm", "list", "packages", "-d"]) or ""
        packages = [
            line.replace("package:", "").strip()
            for line in disabled.splitlines()
            if line.strip()
        ]
        with open(BACKUP_FILE, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "device_id": self.device_id,
                    "branch": self.brand,
                    "disabled_packages": packages,
                },
                f,
                indent=2,
            )
        print(f"✅ Respaldo guardado en {BACKUP_FILE}")
        return BACKUP_FILE

    def debloat(self, dry_run=False):
        """Disables the bloatware for the detected brand.

        With dry_run=True nothing is touched on the device: it only prints
        what would be disabled.
        """
        debloat_list = load_debloat_list(DEBLOAT_LIST_PATH)
        packages = select_packages(debloat_list, self.brand)

        already_disabled = set(self.controller.get_disabled_packages())
        to_disable = [p for p in packages if p["id"] not in already_disabled]

        print(f"Perfil de limpieza: {self.brand}")
        print(
            f"Paquetes objetivo: {len(packages)} "
            f"({len(already_disabled & {p['id'] for p in packages})} ya desactivados)"
        )

        if dry_run:
            print("\n[DRY-RUN] No se realizara ningun cambio en el dispositivo.")
            for pkg in to_disable:
                print(f"  Se desactivaria: {pkg['name']} ({pkg['id']})")
            skipped_high = [
                p for p in select_packages(debloat_list, self.brand, include_high=True)
                if p.get("risk", "low") == "high"
            ]
            for pkg in skipped_high:
                print(f"  Se omite (riesgo alto): {pkg['name']} ({pkg['id']})")
            return []

        disabled_by_tool = []
        for pkg in to_disable:
            print(f"Desactivando {pkg['name']} ({pkg['id']})...")
            if self.controller.disable_package(pkg["id"]):
                disabled_by_tool.append(pkg["id"])
        print(f"Perfil {self.brand} completado. {len(disabled_by_tool)} apps desactivadas.")

        if disabled_by_tool:
            data = {"disabled_by_tool": []}
            if os.path.exists(BACKUP_FILE):
                try:
                    with open(BACKUP_FILE, "r", encoding="utf-8") as f:
                        data = json.load(f)
                except (json.JSONDecodeError, OSError):
                    data = {"disabled_by_tool": []}
                if not isinstance(data, dict):
                    data = {"disabled_by_tool": []}
            existing = set(data.get("disabled_by_tool", []))
            data["disabled_by_tool"] = sorted(existing | set(disabled_by_tool))
            with open(BACKUP_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        return disabled_by_tool

    def restore(self, backup_file=None):
        backup_file = backup_file or BACKUP_FILE
        print("Restaurando sistema a estado original...")
        if not os.path.exists(backup_file):
            print(f"No se encontro archivo de respaldo ({backup_file}).")
            return 0
        try:
            with open(backup_file, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (json.JSONDecodeError, OSError) as e:
            print(f"No se pudo leer el respaldo: {e}")
            return 0
        if isinstance(data, list):
            pkgs = data
        else:
            pkgs = data.get("disabled_by_tool") or data.get("disabled_packages") or []

        restored = 0
        for pkg_id in pkgs:
            if self.controller.enable_package(pkg_id):
                restored += 1
        print(f"✅ Sistema restaurado ({restored}/{len(pkgs)} paquetes reactivados).")
        return restored


if __name__ == "__main__":
    try:
        app = CleanYourPhone()
    except DebloatListError as e:
        print(f"❌ debloat_list.json invalido: {e}")
        sys.exit(1)

    if not app.setup():
        print("\nNo se pudo ejecutar el proceso. Por favor, conecta el movil y acepta la huella de ADB.")
        sys.exit(1)

    if "--restore" in sys.argv:
        app.restore()
    elif "--dry-run" in sys.argv:
        app.debloat(dry_run=True)
    else:
        app.backup()
        app.debloat()
        print("\nPROCESO COMPLETADO. Tu dispositivo ahora es mas rapido y privado.")
        print(f"Para revertir: python3 execute_clean.py --restore (respaldo en {BACKUP_FILE})")
