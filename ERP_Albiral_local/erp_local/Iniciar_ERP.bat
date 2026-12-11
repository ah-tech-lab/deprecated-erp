@echo off
chcp 65001 >nul
cd /d "%~dp0"
title ERP Albiral - Servidor (no cerrar esta ventana)
echo Iniciando el servidor del ERP...
echo Abre en este PC:  http://localhost:8000
echo Desde las tabletas:  http://IP-DE-ESTE-PC:8000
echo (Para parar el servidor, cierra esta ventana)
echo.
python server.py
pause
