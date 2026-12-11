@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "OUT=Etiquetas NS para instalar"
echo ============================================================
echo  Creando EtiquetasNS.exe  (tarda 1-2 minutos)
echo ============================================================
python -m pip install --upgrade pyinstaller pyodbc pillow qrcode pywin32
if errorlevel 1 goto error

python -m PyInstaller --noconfirm --clean --onefile --windowed --name EtiquetasNS ^
  --hidden-import win32print --collect-submodules qrcode etiquetas_ns.py
if errorlevel 1 goto error

if exist "%OUT%" rmdir /s /q "%OUT%"
mkdir "%OUT%"
copy /y "dist\EtiquetasNS.exe" "%OUT%\" >nul
copy /y "config.ini" "%OUT%\" >nul
for %%F in ("Logo AH.png" "logoalbiral.jpg" "Logo DC.png" "logo_comunitat_europea.png" "logo_paperera.png") do (
  if exist %%F copy /y %%F "%OUT%\" >nul
)
rem Fuente Century Gothic (por si el otro ordenador no tiene Office)
if exist "%WINDIR%\Fonts\GOTHIC.TTF"  copy /y "%WINDIR%\Fonts\GOTHIC.TTF"  "%OUT%\" >nul
if exist "%WINDIR%\Fonts\GOTHICB.TTF" copy /y "%WINDIR%\Fonts\GOTHICB.TTF" "%OUT%\" >nul

rem Limpieza de ficheros temporales de la compilacion
rmdir /s /q build 2>nul
rmdir /s /q dist 2>nul
del /q EtiquetasNS.spec 2>nul

echo.
echo ============================================================
echo  LISTO. Copia la carpeta "%OUT%" al otro ordenador
echo  y abre EtiquetasNS.exe
echo ============================================================
pause
exit /b 0

:error
echo.
echo *** Ha habido un error. Haz una captura de esta ventana. ***
pause
exit /b 1
