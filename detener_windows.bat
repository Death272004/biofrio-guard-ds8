@echo off
setlocal
cd /d "%~dp0"

where py >nul 2>&1
if %errorlevel%==0 (
  py -3 iniciar_todo.py --solo-detener
  goto :fin
)

where python >nul 2>&1
if %errorlevel%==0 (
  python iniciar_todo.py --solo-detener
  goto :fin
)

echo [ERROR] No se encontro Python 3 en el PATH.

:fin
echo.
pause
