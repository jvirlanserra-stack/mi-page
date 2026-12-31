@echo off
call "%~dp0¡ limpiar.bat"

for %%I in ("%~dp0.") do set "CARPETA=%%~nxI"

echo.
echo Pulse para continuar. Va a borrar las neuronas de la IA %CARPETA%.
pause

del /f /q "%~dp0..\..\Python\%CARPETA%\neuronas_%CARPETA%.json"

echo Archivo de neuronas eliminado.
pause