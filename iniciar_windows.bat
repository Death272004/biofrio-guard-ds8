@echo off
setlocal
cd /d "%~dp0"

where py >nul 2>&1
if %errorlevel%==0 (
  py -3 iniciar_todo.py %*
  goto :fin
)

where python >nul 2>&1
if %errorlevel%==0 (
  python iniciar_todo.py %*
  goto :fin
)

echo [ERROR] No se encontro Python 3 instalado en Windows.
echo Descargalo desde https://www.python.org/downloads/ y marca "Add python.exe to PATH".

:fin
echo.
pause
