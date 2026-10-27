#!/bin/bash
# CleanYourPhone One-Liner Installer/Runner
# Usage: curl -sSL https://raw.githubusercontent.com/DaniVilla01/CleanYourPhone/main/run.sh | bash

echo "🚀 Starting CleanYourPhone One-Liner..."

# 1. Create a temporary directory
TMP_DIR=$(mktemp -d)
cd $TMP_DIR

# 2. Download the project files
echo "📥 Downloading project files from GitHub..."
git clone https://github.com/DaniVilla01/CleanYourPhone.git .

# 3. Check for Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install it first."
    exit 1
fi

# 4. Install dependencies
echo "📦 Installing dependencies..."
pip install -r requirements.txt --quiet || pip install fastapi uvicorn pydantic --quiet

# 5. Execute the cleaner
echo "📱 Verifying device connection..."
python3 execute_clean.py

# 6. Cleanup
cd ~
rm -rf $TMP_DIR
echo "✨ Process finished. You can now disconnect your device!"
