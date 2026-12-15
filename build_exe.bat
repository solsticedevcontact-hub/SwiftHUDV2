@echo off
echo === Building SwiftHUD.exe ===
python -m pip install -r requirements.txt
pyinstaller --noconfirm --onefile --windowed --uac-admin ^
  --name SwiftHUD --version-file version_info.txt ^
  --icon assets\icon.ico --add-data "assets;assets" ^
  --collect-all customtkinter --collect-all keyboard ^
  swifthud.py
echo.
echo Done: dist\SwiftHUD.exe
echo Next: run sign_exe.ps1 (PowerShell as Administrator) to sign it.
pause
