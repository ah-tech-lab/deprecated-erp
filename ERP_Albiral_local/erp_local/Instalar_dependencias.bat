@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Instalando dependencias del ERP (Flask, Waitress, pyodbc)...
python -m pip install -r requirements.txt
echo.
echo Hecho. Ya puedes iniciar el servidor con Iniciar_ERP.bat
pause
