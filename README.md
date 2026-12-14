# 📱 CleanYourPhone

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](./LICENSE)
[![Platform: Android](https://img.shields.io/badge/Platform-Android-green.svg)]()
[![Status: Active](https://img.shields.io/badge/Status-Active-blue.svg)]()

**CleanYourPhone** is an ADB-based debloater that disables manufacturer bloatware,
intrusive telemetry and ad services on Android devices **without root**.

Unlike "cleaner" apps that only clear cache, CleanYourPhone uses ADB
(Android Debug Bridge) to disable system packages for the current user
(`pm disable-user --user 0`), which can be fully reverted with a single command.

---

## ✨ Key Features

- 🚀 **Deep Debloat**: Disables pre-installed system apps and services that are
  normally impossible to uninstall.
- 🛡️ **Privacy First**: Targets telemetry, data collection and system-integrated ads.
- 📺 **TV-Style Dashboard**: A minimalist dark dashboard with glow effects.
- 💾 **Reversible Changes**: A snapshot is created before every optimization and
  every package disabled by the tool is recorded, so `/restore` (or
  `--restore`) re-enables exactly what was changed.
- 🎯 **Auto-Brand Detection**: Detects Samsung, Xiaomi/Redmi/Poco, Google Pixel
  and applies both the generic (`global`) and brand-specific profiles.
- 🖥️ **No external dependencies**: just Python 3 and `adb`.

---

## 🛠️ Quick Start Guide

### 1. Prepare your device
- Go to **Settings → About Phone**.
- Tap **Build Number** 7 times to unlock Developer Options.
- Go to **Developer Options** and enable **USB Debugging**.
- Install Android platform-tools (`adb`) and make sure `adb` is in your PATH
  ([Windows](https://developer.android.com/tools/releases/platform-tools),
  `sudo apt install adb` / `brew install android-platform-tools`).

### 2. Run the tool

**Option A — One-liner installer**
```bash
# macOS / Linux
curl -sSL https://raw.githubusercontent.com/DaniVilla01/CleanYourPhone/main/run.sh | bash
```
```powershell
# Windows (PowerShell)
irm https://raw.githubusercontent.com/DaniVilla01/CleanYourPhone/main/run.ps1 | iex
```
Or use `run.bat` from a CMD prompt (it downloads `run.ps1` and forwards the
arguments; requires `powershell`, available on every Windows 10/11):
```bat
curl -sSL -o run.bat https://raw.githubusercontent.com/DaniVilla01/CleanYourPhone/main/run.bat && run.bat
```

It downloads the project in a temporary folder, runs it in an isolated virtual
environment and **keeps the safety backup** in `~/.cleanyourphone/backups`
(`%USERPROFILE%\.cleanyourphone\backups` on Windows).

Installer options (environment variables, work with the one-liners):

| Variable           | Effect                                                   |
| :----------------- | :------------------------------------------------------- |
| `CYP_DASHBOARD=1`  | Start the web dashboard (`http://127.0.0.1:8000`)        |
| `CYP_DRY_RUN=1`    | Preview changes without modifying the device             |
| `CYP_RESTORE=1`    | Re-enable the packages disabled by the tool              |
| `CYP_SKIP_DEPS=1`  | Skip dependency installation                             |
| `CYP_BACKUP_DIR`   | Custom backup directory (default `~/.cleanyourphone/backups`) |

On Windows you can also download the script and use native switches:
`powershell -ExecutionPolicy Bypass -File run.ps1 -Dashboard` (also `-DryRun`,
`-Restore`, `-SkipDeps`). On Linux/macOS the same options can be passed in front
of the one-liner (`CYP_DASHBOARD=1 curl -sSL .../run.sh | bash`, or `CYP_DRY_RUN=1`
/ `CYP_RESTORE=1`).

**Option B — Dashboard (API + UI)**
```bash
pip install -r requirements.txt
python main.py            # http://127.0.0.1:8000
# Open http://127.0.0.1:8000 in your browser
```
The server binds to `127.0.0.1` by default (override with `CYP_HOST` / `CYP_PORT`).
CORS only allows local origins; add more with `CYP_ALLOWED_ORIGINS` (comma-separated).
Set `CYP_API_TOKEN` to require `Authorization: Bearer <token>` on mutating
endpoints (`/optimize`, `/backup`, `/restore`); the dashboard picks it up via
`?token=<token>` in the URL.

**Option C — CLI script**
```bash
python3 execute_clean.py --dry-run  # preview what would be disabled
python3 execute_clean.py            # backup + debloat
python3 execute_clean.py --restore  # re-enable packages disabled by the tool
```

Already-disabled packages are skipped, so repeated runs are idempotent.

**Option D — AI agent**
Paste the contents of `execute_clean.py` into a chat with an AI agent that has ADB access.

### API endpoints

| Method | Path       | Description                                              |
| :----- | :--------- | :------------------------------------------------------- |
| GET    | `/`        | Dashboard UI                                             |
| GET    | `/status`  | ADB connection status                                    |
| GET    | `/brands`  | Available brand profiles                                 |
| GET    | `/scan`    | Installed bloatware found on the device                  |
| POST   | `/optimize`| `{ "brand": "auto", "dry_run": false }` (brands: `auto`, `global`, `samsung`, `xiaomi`, `google`) |
| POST   | `/backup`  | Creates a system snapshot                                |
| POST   | `/restore` | Re-enables packages disabled by this tool                |

---

## 📂 Project Structure

- `main.py`: FastAPI backend + serves the dashboard.
- `ui_prototype.html`: Dashboard interface.
- `adb_controller.py`: ADB communication and safe command handling.
- `backup_manager.py`: Snapshots and change tracking.
- `debloat_list.json`: Single source of truth for bloatware packages.
- `debloat.py`: Validation and selection helpers for the debloat database.
- `execute_clean.py`: Standalone CLI / AI-agent script.
- `run.sh`: One-liner installer for macOS/Linux.
- `run.ps1` / `run.bat`: One-liner installer for Windows (PowerShell / CMD wrapper).
- `tests/`: Unit tests (`python3 -m unittest discover -s tests`).

---

## 🧪 Tests

```bash
pip install -r requirements-dev.txt
python3 -m unittest discover -s tests -v
```
CI runs the same suite on every push/PR (`.github/workflows/tests.yml`).

---

## ⚖️ License

Distributed under the MIT License. See [LICENSE](./LICENSE).

**Disclaimer**: *Use this tool at your own risk. Modifying system packages can
affect device behavior. Always keep a backup; high-risk packages such as
`com.google.android.gms` are skipped by default.*
