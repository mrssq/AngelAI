@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" goto setup
if not exist "dist\index.html" goto setup
:run
".venv\Scripts\python.exe" launch.py
if errorlevel 1 pause
exit /b
:setup
call Setup.cmd
if errorlevel 1 exit /b 1
goto run
