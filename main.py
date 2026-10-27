from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import json
import os
from adb_controller import ADBController
from backup_manager import BackupManager

app = FastAPI(title="CleanYourPhone API")

# Enable CORS for the HTML frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Controllers
controller = ADBController()
backup_manager = BackupManager(controller)

# Load debloat list
with open("debloat_list.json", "r") as f:
    DEBLOAT_LIST = json.load(f)

class OptimizationRequest(BaseModel):
    brand: str = "global"

@app.get("/status")
async def get_status():
    """Checks if the Android device is connected via ADB."""
    connected = controller.check_connection()
    return {
        "connected": connected,
        "device_id": controller.device_id if connected else "None",
        "message": "Device ready" if connected else "Device not found. Enable USB Debugging."
    }

@app.get("/scan")
async def scan_device():
    """Scans the device for installed bloatware based on the list."""
    if not controller.check_connection():
        raise HTTPException(status_code=400, detail="Device not connected")

    installed = controller.get_installed_packages()
    found_bloatware = []

    # Scan through all brands in the list
    for brand, data in DEBLOAT_LIST.items():
        for pkg in data["packages"]:
            if pkg["id"] in installed:
                found_bloatware.append(pkg)

    return {
        "count": len(found_bloatware),
        "packages": found_bloatware
    }

@app.post("/optimize")
async def optimize_device(req: OptimizationRequest):
    """Disables bloatware for the specified brand."""
    if not controller.check_connection():
        raise HTTPException(status_code=400, detail="Device not connected")

    # Always backup before optimizing
    backup_manager.create_system_snapshot(f"auto_backup_{req.brand}.json")

    brand_data = DEBLOAT_LIST.get(req.brand.lower())
    if not brand_data:
        raise HTTPException(status_code=404, detail="Brand not found in debloat list")

    disabled_count = 0
    for pkg in brand_data["packages"]:
        # Only disable low/medium risk by default
        if pkg["risk"] != "high":
            result = controller.disable_package(pkg["id"])
            if result:
                disabled_count += 1

    return {"status": "success", "disabled_count": disabled_count, "brand": req.brand}

@app.post("/backup")
async def create_backup():
    """Manually creates a system backup."""
    if not controller.check_connection():
        raise HTTPException(status_code=400, detail="Device not connected")

    path = backup_manager.create_system_snapshot()
    return {"status": "success", "backup_path": path}

@app.post("/restore")
async def restore_system():
    """Restores disabled packages from the last backup."""
    if not controller.check_connection():
        raise HTTPException(status_code=400, detail="Device not connected")

    # Restore from the default backup file
    backup_manager.restore_packages()
    return {"status": "success", "message": "System restored to stock state."}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
