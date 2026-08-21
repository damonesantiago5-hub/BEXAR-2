@echo off
REM Lanzador de Bexar: abre la aplicacion sin la ventana de consola detras.
cd /d "%~dp0"
where pythonw >nul 2>&1
if errorlevel 1 goto usarPython
start "" pythonw main.py
goto fin
:usarPython
python main.py
:fin
