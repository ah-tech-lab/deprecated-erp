@echo off
chcp 65001 >nul
set "ERPDIR=%~dp0"
set "STARTUP=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
> "%STARTUP%\ERP_Albiral.bat" echo @echo off
>> "%STARTUP%\ERP_Albiral.bat" echo cd /d "%ERPDIR%"
>> "%STARTUP%\ERP_Albiral.bat" echo start "" "%ERPDIR%Iniciar_ERP.bat"
echo.
echo  LISTO. El ERP arrancara solo cada vez que enciendas el PC.
echo.
echo  Para desactivarlo: pulsa Win+R, escribe  shell:startup  y borra
echo  el archivo  ERP_Albiral.bat  de esa carpeta.
echo.
pause
