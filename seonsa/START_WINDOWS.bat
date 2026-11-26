@echo off
chcp 65001 >nul
cd /d "%~dp0"
title 선사시대 서버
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
echo Python 3 is required. Install it from https://www.python.org/downloads/ and try again.
pause
exit /b 1
