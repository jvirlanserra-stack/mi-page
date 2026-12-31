@echo off
for %%I in ("%~dp0.") do set "CARPETA=%%~nxI"
echo Pulse para continuar. Va a limpiar la memoria de la IA %CARPETA%.
pause


if exist "%~dp0..\..\Python\%CARPETA%\__pycache__" (
    rmdir /s /q "%~dp0..\..\Python\%CARPETA%\__pycache__"
    echo Carpeta __pycache__ eliminada.
) else (
    echo No se encontro la carpeta __pycache__.
)

pause