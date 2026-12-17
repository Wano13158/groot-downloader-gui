@echo off
python -m pip install --upgrade pip pyinstaller
pip install -r requirements.txt
pyinstaller --onefile --windowed --name GrootDownloader app.py
echo Built: dist\GrootDownloader.exe
