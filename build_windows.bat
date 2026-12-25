@echo off
chcp 65001 >nul
echo [1/3] Cai dat thu vien can thiet (PyQt6, PyInstaller)...
python -m pip install -r requirements.txt

echo.
echo [2/3] Dang dong goi PrivacyShield.exe...
python -m PyInstaller --noconfirm --clean PrivacyShield.spec

echo.
if exist dist\PrivacyShield.exe (
    echo [3/3] Xong! File ung dung nam tai: dist\PrivacyShield.exe
) else (
    echo [!] Dong goi that bai. Vui long kiem tra log o tren.
)
pause
