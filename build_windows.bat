@echo off
python -m pip install --upgrade pip pyinstaller
pip install -r requirements.txt
pyinstaller --onefile --windowed --icon packaging\windows\app.ico --collect-all yt_dlp_ejs --name GrootDownloader app.py
echo Built: dist\GrootDownloader.exe
