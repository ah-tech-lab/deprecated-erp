@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Consultando Kais (OF 2018 AH17BTX)... espera unos segundos.
python kais_q.py
echo.
echo Resultado guardado en kais_resultado.txt
pause
