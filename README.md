# 📱 CleanYourPhone

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Platform: Android](https://img.shields.io/badge/Platform-Android-green.svg)]()
[![Status: Active](https://img.shields.io/badge/Status-Active-blue.svg)]()

**CleanYourPhone** is a high-performance, system-level debloater designed to rescue your Android device from manufacturer bloatware, intrusive telemetry, and hidden ad services. 

Unlike standard "cleaner" apps, CleanYourPhone operates via ADB (Android Debug Bridge) to **disable** system packages that are normally impossible to remove, resulting in a faster, leaner, and more private experience.

---

## ✨ Key Features

- 🚀 **Deep Debloat**: Targets root-level system apps that slow down your device.
- 🛡️ **Privacy First**: Disables telemetry, data collection, and system-integrated ads.
- 📺 **TV-Style Dashboard**: A stunning, minimalist, and fluid UI inspired by modern Smart TV interfaces.
- 💾 **Zero-Risk Safety**: Automatic system snapshots. Restore your device to stock state with a single click.
- 🎯 **Auto-Brand Detection**: Automatically detects if you're using a Samsung, Xiaomi, Google Pixel, or other device to apply the perfect cleaning profile.

---

## 📊 The Impact: Before vs. After

| Feature | Stock Android | With CleanYourPhone |
| :--- | :---: | :---: |
| **Background Processes** | 120+ | 60-80 |
| **System Ads** | 📢 Frequent | 🔇 None |
| **RAM Usage (Idle)** | High | Optimized |
| **Battery Drain** | Moderate/High | Improved |
| **Privacy** | Telemetry Active | Telemetry Blocked |

---

## 🛠️ Quick Start Guide

### 1. Prepare your Device
- Go to **Settings** $\rightarrow$ **About Phone**.
- Tap **Build Number** 7 times to unlock Developer Options.
- Go to **Developer Options** and enable **USB Debugging**.

### 2. Run the Tool
**Option A: AI-Driven Execution (The "Magic" Way)**
Simply copy the contents of `execute_clean.py` and paste it into a chat with a capable AI agent (like Claude) with ADB access.

**Option B: Manual Execution**
```bash
# Install dependencies
pip install fastapi uvicorn pydantic

# Start the Backend
python main.py

# Open ui_prototype.html in your browser
```

---

## 📂 Project Structure

- `execute_clean.py`: The autonomous "one-click" script for AI agents.
- `main.py`: The API backend for the visual dashboard.
- `ui_prototype.html`: The high-end visual interface.
- `adb_controller.py`: The core engine handling ADB communications.
- `debloat_list.json`: The master database of bloatware packages.
- `backup_manager.py`: The safety system for system snapshots.

---

## ⚖️ License
Distributed under the MIT License. See `LICENSE` for more information.

**Disclaimer**: *Use this tool at your own risk. While designed for safety, modifying system packages can affect device behavior. Always ensure a backup is created.*
