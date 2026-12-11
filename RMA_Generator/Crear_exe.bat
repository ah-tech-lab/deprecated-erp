@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Crear ejecutable - Generador RMA

echo ============================================
echo   Creando "Generador RMA.exe"
echo ============================================
echo.

set PY=
where py >nul 2>nul && set PY=py
if not defined PY where python >nul 2>nul && set PY=python
if not defined PY (
  echo No se ha encontrado Python en este ordenador.
  pause
  exit /b 1
)

echo [1/3] Instalando herramientas necesarias...
%PY% -m pip install --user --upgrade reportlab pypdf pillow pyinstaller
if errorlevel 1 goto error

echo.
echo [2/3] Generando el ejecutable (puede tardar 1-2 minutos)...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
%PY% -m PyInstaller --noconfirm --clean --onefile --windowed ^
  --name "Generador RMA" ^
  --icon "assets\rma.ico" ^
  --add-data "RMA Template.pdf;." ^
  --add-data "assets;assets" ^
  rma_generator.py
if errorlevel 1 goto error

echo.
echo [3/3] Preparando la carpeta para distribuir...
if not exist "EXE para distribuir" mkdir "EXE para distribuir"
copy /y "dist\Generador RMA.exe" "EXE para distribuir\" >nul
if errorlevel 1 goto error
rmdir /s /q build
rmdir /s /q dist
del /q "Generador RMA.spec" 2>nul

echo.
echo ============================================
echo   LISTO
echo   El ejecutable esta en la carpeta:
echo   "EXE para distribuir\Generador RMA.exe"
echo ============================================
explorer "EXE para distribuir"
pause
exit /b 0

:error
echo.
echo *** Ha ocurrido un error. Revisa los mensajes de arriba. ***
pause
exit /b 1
