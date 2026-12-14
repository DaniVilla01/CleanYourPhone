from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

import os
import sys

from adb_controller import ADBController, ADBError
from backup_manager import BackupManager
from debloat import (
    DebloatListError,
    find_installed_packages,
    load_debloat_list,
    select_packages,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEBLOAT_LIST_PATH = os.path.join(BASE_DIR, "debloat_list.json")
UI_PATH = os.path.join(BASE_DIR, "ui_prototype.html")

app = FastAPI(title="CleanYourPhone API")

# Restrict CORS to the local dashboard (served from disk or by this server).
ALLOWED_ORIGINS = [
    "http://localhost:8000",
    "http://127.0.0.1:8000",
    "http://localhost:5500",
    "http://127.0.0.1:5500",
]
extra_origins = os.environ.get("CYP_ALLOWED_ORIGINS", "")
if extra_origins:
    ALLOWED_ORIGINS.extend(o.strip() for o in extra_origins.split(",") if o.strip())

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

# Optional bearer token for mutating endpoints. If unset, local-only access
# relies on the 127.0.0.1 bind and the CORS restrictions above.
API_TOKEN = os.environ.get("CYP_API_TOKEN", "").strip()

# Initialize Controllers
controller = ADBController()
backup_manager = BackupManager(controller)

# Load and validate debloat list (single source of truth)
try:
    DEBLOAT_LIST = load_debloat_list(DEBLOAT_LIST_PATH)
except DebloatListError as e:
    print(f"Invalid debloat_list.json: {e}", file=sys.stderr)
    raise SystemExit(1) from e


class OptimizationRequest(BaseModel):
    brand: str = "auto"
    dry_run: bool = False


def _check_auth(request: Request):
    if not API_TOKEN:
        return
    header = request.headers.get("authorization", "")
    expected = f"Bearer {API_TOKEN}"
    if header != expected:
        raise HTTPException(status_code=401, detail="Invalid or missing API token")


def _require_connection():
    try:
        connected = controller.check_connection()
    except ADBError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    if not connected:
        raise HTTPException(status_code=400, detail="Device not connected")


def _resolve_brand(brand: str) -> str:
    """Validates a requested brand against the debloat list."""
    key = (brand or "").strip().lower()
    if key == "auto":
        try:
            return controller.detect_brand()
        except ADBError as e:
            raise HTTPException(status_code=503, detail=str(e)) from e
    if key not in DEBLOAT_LIST:
        raise HTTPException(
            status_code=404,
            detail=f"Brand '{brand}' not found. Available: {', '.join(sorted(DEBLOAT_LIST))}",
        )
    return key


@app.get("/")
def dashboard():
    """Serves the dashboard UI on the same origin as the API."""
    return FileResponse(UI_PATH, media_type="text/html")


@app.get("/status")
def get_status():
    """Checks if the Android device is connected via ADB."""
    try:
        connected = controller.check_connection()
    except ADBError as e:
        return {"connected": False, "device_id": "None", "message": str(e)}
    return {
        "connected": connected,
        "device_id": controller.device_id if connected else "None",
        "message": "Device ready" if connected else "Device not found. Enable USB Debugging.",
    }


@app.get("/brands")
def get_brands():
    """Lists the available brand profiles."""
    return {
        "brands": [
            {
                "id": key,
                "description": data.get("description", ""),
                "package_count": len(data.get("packages", [])),
            }
            for key, data in DEBLOAT_LIST.items()
        ]
    }


@app.get("/scan")
def scan_device():
    """Scans the device for installed bloatware based on the list."""
    _require_connection()

    installed = controller.get_installed_packages()
    found_bloatware = find_installed_packages(DEBLOAT_LIST, installed)

    return {
        "count": len(found_bloatware),
        "brand": controller.detect_brand(),
        "packages": found_bloatware,
    }


@app.post("/optimize")
def optimize_device(req: OptimizationRequest, request: Request):
    """Disables bloatware for the specified brand."""
    _check_auth(request)
    _require_connection()

    brand = _resolve_brand(req.brand)
    packages = select_packages(DEBLOAT_LIST, brand)

    # Skip packages that are already disabled on the device.
    try:
        already_disabled = set(controller.get_disabled_packages())
    except ADBError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e

    to_disable = [p for p in packages if p["id"] not in already_disabled]

    if req.dry_run:
        return {
            "status": "dry_run",
            "brand": brand,
            "would_disable": [p["id"] for p in to_disable],
            "already_disabled": sorted(p["id"] for p in packages if p["id"] in already_disabled),
            "skipped_high_risk": [
                p["id"] for p in select_packages(DEBLOAT_LIST, brand, include_high=True)
                if p.get("risk", "low") == "high"
            ],
        }

    # Always backup before optimizing (safe snapshot of current state)
    backup_manager.create_system_snapshot(f"auto_backup_{brand}.json")

    disabled = []
    for pkg in to_disable:
        if controller.disable_package(pkg["id"]):
            disabled.append(pkg["id"])

    # Record what this tool disabled so /restore can undo it.
    backup_manager.record_changes(disabled)

    return {
        "status": "success",
        "disabled_count": len(disabled),
        "disabled_packages": disabled,
        "already_disabled_count": len(packages) - len(to_disable),
        "brand": brand,
    }


@app.post("/backup")
def create_backup(request: Request):
    """Manually creates a system backup."""
    _check_auth(request)
    _require_connection()

    path = backup_manager.create_system_snapshot()
    return {"status": "success", "backup_path": os.path.basename(path)}


@app.post("/restore")
def restore_system(request: Request):
    """Restores packages disabled by this tool (or the last snapshot)."""
    _check_auth(request)
    _require_connection()

    restored = backup_manager.restore_last()
    return {
        "status": "success",
        "restored_count": restored,
        "message": "System restored to previous state.",
    }


if __name__ == "__main__":
    import uvicorn

    host = os.environ.get("CYP_HOST", "127.0.0.1")
    port = int(os.environ.get("CYP_PORT", "8000"))
    uvicorn.run(app, host=host, port=port)
