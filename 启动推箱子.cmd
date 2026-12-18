@echo off
setlocal
pushd "%~dp0" || exit /b 1
python -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>&1
if errorlevel 1 (
    py -3 -B sokoban_gui.py
) else (
    python -B sokoban_gui.py
)
set "rc=%errorlevel%"
popd
if not "%rc%"=="0" echo Please check your Python 3 installation.
if not "%rc%"=="0" pause
exit /b %rc%
