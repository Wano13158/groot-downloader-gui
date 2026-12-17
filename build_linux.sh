#!/usr/bin/env bash
set -e
python3 -m pip install --upgrade pip pyinstaller
pip install -r requirements.txt
pyinstaller --onefile --windowed --name groot-downloader app.py
echo "Built: dist/groot-downloader"
