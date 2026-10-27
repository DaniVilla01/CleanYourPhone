# ==============================================================================
# PROJECT: CleanYourPhone (Prompt-Driven Android Debloater)
# DESCRIPTION: System-level optimization tool to be executed via AI agent.
# VERSION: 2.1 (Fix Encoding & Auto-Brand Detection)
# ==============================================================================

import subprocess
import json
import os
import sys

# Set stdout to handle utf-8 for emojis in Windows terminal
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# --- CONFIGURATION: Bloatware Database ---
DEBLOAT_LIST = {
    "google": [
        {"id": "com.google.android.googlesearch", "name": "Google Search App"},
        {"id": "com.google.android.apps.tachyon", "name": "Google Duo"},
        {"id": "com.google.android.apps.photos", "name": "Google Photos"},
        {"id": "com.google.android.apps.wellbeing", "name": "Digital Wellbeing"},
    ],
    "samsung": [
        {"id": "com.samsung.android.bixby.agent", "name": "Bixby Voice"},
        {"id": "com.sec.android.app.sbrowser", "name": "Samsung Internet"},
        {"id": "com.samsung.android.messaging", "name": "Samsung Messages"},
    ],
    "xiaomi": [
        {"id": "com.miui.analytics", "name": "MIUI Analytics"},
        {"id": "com.miui.msa.global", "name": "MIUI System Ads"},
        {"id": "com.miui.hybrid", "name": "Quick Apps"},
    ],
    "global": [
        {"id": "com.google.android.gms", "name": "Google Play Services (Risk High)", "risk": "high"},
    ]
}

class CleanYourPhone:
    def __init__(self):
        self.device_id = None
        self.brand = "global"

    def run_adb(self, command):
        cmd = ["adb"]
        if self.device_id: cmd.extend(["-s", self.device_id])
        cmd.extend(command)
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True, encoding='utf-8')
            return result.stdout.strip()
        except Exception as e:
            return f"Error: {str(e)}"

    def setup(self):
        print("Verificando conexion con el dispositivo...")
        devices = self.run_adb(["devices"])
        lines = devices.splitlines()
        if len(lines) > 1:
            self.device_id = lines[1].split()[0]
            print(f"✅ Dispositivo detectado: {self.device_id}")

            brand_raw = self.run_adb(["shell", "getprop", "ro.product.brand"]).lower()
            print(f"Smartphone detectado: {brand_raw.capitalize()}")

            if "samsung" in brand_raw: self.brand = "samsung"
            elif "xiaomi" in brand_raw or "redmi" in brand_raw or "poco" in brand_raw: self.brand = "xiaomi"
            elif "google" in brand_raw or "pixel" in brand_raw: self.brand = "google"
            else: self.brand = "global"

            print(f"Perfil de limpieza asignado: {self.brand}")
            return True
        print("❌ Ningun dispositivo detectado. Asegúrate de activar la Depuración USB.")
        return False

    def backup(self):
        print("Creando respaldo de seguridad...")
        disabled = self.run_adb(["shell", "pm list packages -d"])
        with open("system_backup.json", "w", encoding='utf-8') as f:
            f.write(disabled)
        print("✅ Respaldo guardado en system_backup.json")

    def debloat(self):
        for target in ["global", self.brand]:
            if target == self.brand and self.brand == "global": continue

            print(f"Limpiando perfil: {target}...")
            packages = DEBLOAT_LIST.get(target, [])
            count = 0
            for pkg in packages:
                if pkg.get("risk") == "high":
                    print(f"Saltando {pkg['name']} por seguridad (Riesgo Alto).")
                    continue

                print(f"Desactivando {pkg['name']} ({pkg['id']})...")
                res = self.run_adb(["shell", "pm disable-user --user 0", pkg['id']])
                if "disabled" in res.lower() or "Error" not in res:
                    count += 1
            print(f"Perfil {target} completado. {count} apps desactivadas.")

    def restore(self):
        print("Restaurando sistema a estado original...")
        if not os.path.exists("system_backup.json"):
            print("No se encontro archivo de respaldo.")
            return
        with open("system_backup.json", "r", encoding='utf-8') as f:
            pkgs = f.read().splitlines()
        for p in pkgs:
            pkg_id = p.replace("package:", "")
            self.run_adb(["shell", "pm enable", pkg_id])
        print("✅ Sistema restaurado.")

if __name__ == "__main__":
    app = CleanYourPhone()
    if app.setup():
        app.backup()
        app.debloat()
        print("\nPROCESO COMPLETADO. Tu dispositivo ahora es mas rapido y privado.")
    else:
        print("\nNo se pudo ejecutar el proceso. Por favor, conecta el movil y acepta la huella de ADB.")
