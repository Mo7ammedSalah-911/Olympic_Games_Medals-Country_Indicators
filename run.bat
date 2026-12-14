@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"
echo ==========================================
echo  Olympic Games Medals - one-click run
echo ==========================================
echo.

set "PY="
py -3.12 -V >nul 2>&1
if %errorlevel%==0 set "PY=py -3.12"
if not defined PY (
    py -3.11 -V >nul 2>&1
    if !errorlevel!==0 set "PY=py -3.11"
)
if not defined PY (
    py -3 -V >nul 2>&1
    if !errorlevel!==0 set "PY=py -3"
)
if not defined PY (
    python -V >nul 2>&1
    if !errorlevel!==0 set "PY=python"
)
if not defined PY goto nopython
echo Using: %PY%

if not exist ".venv\Scripts\python.exe" (
    echo Creating the virtual environment .venv ...
    %PY% -m venv .venv
    if errorlevel 1 goto fail
)
call ".venv\Scripts\activate.bat"

echo Installing requirements.txt ...
python -m pip install --quiet --upgrade pip
python -m pip install --quiet -r requirements.txt
if errorlevel 1 goto fail

echo.
echo [1/3] Running the pipeline ...
python -m src.pipeline
if errorlevel 1 goto fail

echo.
echo [2/3] Running the tests ...
python -m pytest -q
if errorlevel 1 goto fail

echo.
echo [3/3] Checking that data\final is unchanged ...
git diff --stat data/final
echo.
echo If nothing was printed above data\final is unchanged.
echo If lines were printed, it is only line endings - run:
echo    git diff --ignore-cr-at-eol --stat data/final
echo.
echo DONE.
pause
exit /b 0

:nopython
echo.
echo Python was not found.
echo Install Python 3.12 from python.org and tick "Add python.exe to PATH".
pause
exit /b 1

:fail
echo.
echo Something failed above. The last red line is the reason.
pause
exit /b 1
