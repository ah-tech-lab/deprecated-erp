@echo off
cd /d "%~dp0"
echo Generando diagnostico.txt ...
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
 "$o = @();" ^
 "$o += '=== IMPRESORAS ==='; $o += (Get-Printer | Select-Object Name,DriverName,PortName,PrinterStatus,Shared,Type | Format-List | Out-String);" ^
 "$o += '=== DRIVERS ==='; $o += (Get-PrinterDriver | Select-Object Name,MajorVersion,Manufacturer | Format-Table -AutoSize | Out-String -Width 200);" ^
 "$o += '=== PUERTOS ==='; $o += (Get-PrinterPort | Select-Object Name,PrinterHostAddress,PortNumber,Description | Format-Table -AutoSize | Out-String -Width 200);" ^
 "$o += '=== TRABAJOS EN COLA ==='; foreach($p in Get-Printer){ $o += ($p.Name + ':'); $o += (Get-PrintJob -PrinterName $p.Name -ErrorAction SilentlyContinue | Select-Object Id,DocumentName,JobStatus,Size,TotalPages,SubmittedTime | Format-Table -AutoSize | Out-String -Width 200) };" ^
 "$o | Out-File -Encoding utf8 diagnostico.txt"
echo === PYTHON === >> diagnostico.txt
python -c "import sys;print(sys.version)" >> diagnostico.txt 2>&1
python -c "import qrcode;print('qrcode OK')" >> diagnostico.txt 2>&1
python -c "import PIL;print('Pillow', PIL.__version__)" >> diagnostico.txt 2>&1
python -c "import win32print;print('pywin32 OK')" >> diagnostico.txt 2>&1
python -c "import pyodbc;print('pyodbc OK')" >> diagnostico.txt 2>&1
echo Hecho. Ya puedes cerrar esta ventana.
pause
