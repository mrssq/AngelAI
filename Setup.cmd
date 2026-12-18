@echo off
setlocal
cd /d "%~dp0"
set "UV_CACHE_DIR=%CD%\.local\uv"
set "npm_config_cache=%CD%\.local\npm"
where uv >nul 2>nul
if errorlevel 1 (
 echo Install uv and Python 3.11 first. See README.md.
 goto fail
)
uv sync --locked --python 3.11 --no-python-downloads
if errorlevel 1 goto fail
if exist "dist\index.html" goto done
call npm.cmd ci --no-audit --no-fund
if errorlevel 1 goto fail
call npm.cmd run build
if errorlevel 1 goto fail
:done
echo AngelAI environment ready.
exit /b 0
:fail
echo Setup stopped. See README.md and check the preceding error.
pause
exit /b 1
