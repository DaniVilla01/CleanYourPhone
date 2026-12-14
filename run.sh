#!/usr/bin/env bash
# CleanYourPhone One-Liner Installer/Runner
# Usage: curl -sSL https://raw.githubusercontent.com/DaniVilla01/CleanYourPhone/main/run.sh | bash
set -euo pipefail

REPO_URL="https://github.com/DaniVilla01/CleanYourPhone.git"
BACKUP_DIR="${CYP_BACKUP_DIR:-$HOME/.cleanyourphone/backups}"

echo "🚀 Starting CleanYourPhone One-Liner..."

# 1. Create a temporary directory (cleaned up on exit)
TMP_DIR="$(mktemp -d)"
cleanup() { rm -rf "$TMP_DIR"; }
trap cleanup EXIT

# 2. Download the project files
echo "📥 Downloading project files from GitHub..."
if ! git clone --depth 1 "$REPO_URL" "$TMP_DIR"; then
    echo "❌ Could not download the repository. Check your connection."
    exit 1
fi
cd "$TMP_DIR"

# 3. Check for Python and ADB
if ! command -v python3 >/dev/null 2>&1; then
    echo "❌ Python 3 is not installed. Please install it first."
    exit 1
fi
if ! command -v adb >/dev/null 2>&1; then
    echo "❌ ADB is not installed. Install Android platform-tools and retry."
    exit 1
fi

# 4. Install dependencies in an isolated virtual environment
echo "📦 Installing dependencies..."
python3 -m venv .venv
# shellcheck disable=SC1091
source .venv/bin/activate
pip install -r requirements.txt --quiet

# 5. Execute the cleaner. Backups are kept OUTSIDE the temporary directory
#    so the safety snapshot survives after this script exits.
echo "📱 Verifying device connection..."
mkdir -p "$BACKUP_DIR"
CYP_BACKUP_DIR="$BACKUP_DIR" python3 execute_clean.py

echo "✨ Process finished. You can now disconnect your device!"
echo "💾 Safety backup kept at: $BACKUP_DIR/system_backup.json"
echo "↩️  To restore later, run: CYP_BACKUP_DIR=\"$BACKUP_DIR\" python3 execute_clean.py --restore"
