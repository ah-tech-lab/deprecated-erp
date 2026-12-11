@echo off
chcp 65001 >nul
cd /d "%~dp0"

set PY=
where py >nul 2>nul && set PY=py
if not defined PY where python >nul 2>nul && set PY=python
if not defined PY goto nopython

%PY% -c "import reportlab, pypdf, PIL" >nul 2>nul
if errorlevel 1 (
  echo Instalando librerias necesarias - solo la primera vez...
  %PY% -m pip install --user -r requirements.txt
  if errorlevel 1 goto piperror
)

start "" %PY%w rma_generator.py
exit /b 0

:nopython
echo No se ha encontrado Python.
echo Instalalo desde https://www.python.org/downloads/ marcando "Add python.exe to PATH".
pause
exit /b 1

:piperror
echo No se pudieron instalar las librerias. Revisa la conexion a Internet.
pause
exit /b 1
