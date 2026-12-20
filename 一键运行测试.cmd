@echo off
setlocal
python -B "%~dp0tests\run_all.py"
set "result=%errorlevel%"
if /i "%~1"=="" pause
exit /b %result%
