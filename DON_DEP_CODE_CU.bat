@echo off
setlocal
cd /d "%~dp0"
echo Hay dam bao da tat ket noi tu xa va thoat hoan toan phien ban cu.
choice /C YN /M "Xoa duy nhat module ket noi tu xa cu trong thu muc source nay"
if errorlevel 2 exit /b 0
if exist "remote_access.py" del /q "remote_access.py"
if exist "__pycache__\remote_access.*.pyc" del /q "__pycache__\remote_access.*.pyc"
if exist "remote_access.py" (echo Khong xoa duoc file cu. Hay kiem tra quyen ghi. & pause & exit /b 1)
echo Da don code cu. Khong xoa du lieu thiet bi, cau hinh hay chuong trinh khac.
pause
