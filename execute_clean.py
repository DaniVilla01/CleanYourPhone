# ==============================================================================
# PROJECT: CleanYourPhone (Prompt-Driven Android Debloater)
# DESCRIPTION: System-level optimization tool to be executed via AI agent.
# VERSION: 3.0 (Single debloat DB, safe restore, robust ADB handling)
# ==============================================================================

import json
import os
import sys

from adb_controller import ADBController, ADBError

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEBLOAT_LIST_PATH = os.path.join(BASE_DIR, "debloat_list.json")
BACKUP_DIR = os.environ.get("CYP_BACKUP_DIR") or os.getcwd()
BACKUP_FILE = os.path.join(BACKUP_DIR, "system_backup.json")


def load_debloat_list():
    with open(DEBLOAT_LIST_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


DEBLOAT_LIST = load_debloat_list()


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

    def debloat(self):
        # Apply the generic 'global' profile first, then the brand-specific one.
        # 'global' is always applied (it is the only profile on unknown brands).
        targets = ["global"]
        if self.brand != "global":
            targets.append(self.brand)

        disabled_by_tool = []
        for target in targets:
            print(f"Limpiando perfil: {target}...")
            packages = DEBLOAT_LIST.get(target, {}).get("packages", [])
            count = 0
            for pkg in packages:
                if pkg.get("risk") == "high":
                    print(f"Saltando {pkg['name']} por seguridad (Riesgo Alto).")
                    continue

                print(f"Desactivando {pkg['name']} ({pkg['id']})...")
                if self.controller.disable_package(pkg["id"]):
                    disabled_by_tool.append(pkg["id"])
                    count += 1
            print(f"Perfil {target} completado. {count} apps desactivadas.")

        if disabled_by_tool:
            with open(BACKUP_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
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
        with open(backup_file, "r", encoding="utf-8") as f:
            data = json.load(f)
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
    app = CleanYourPhone()
    if not app.setup():
        print("\nNo se pudo ejecutar el proceso. Por favor, conecta el movil y acepta la huella de ADB.")
        sys.exit(1)

    if "--restore" in sys.argv:
        app.restore()
    else:
        app.backup()
        app.debloat()
        print("\nPROCESO COMPLETADO. Tu dispositivo ahora es mas rapido y privado.")
        print(f"Para revertir: python3 execute_clean.py --restore (respaldo en {BACKUP_FILE})")
