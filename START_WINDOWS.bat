@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 goto fallback
py -3 server.py --open
if errorlevel 1 pause
exit /b
:fallback
where python >nul 2>nul
if errorlevel 1 goto missing
python server.py --open
if errorlevel 1 pause
exit /b
:missing
echo Python 3 is required. Install it from python.org and try again.
pause
exit /b 1
