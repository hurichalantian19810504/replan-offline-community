@echo off
setlocal
pushd "%~dp0"
if errorlevel 1 exit /b 1
set "MODE=--open"
if /i "%~1"=="--check" set "MODE=meeting.json"
where py >nul 2>nul
if errorlevel 1 goto python
py -3 -B -S -c "import sys; sys.exit(sys.version_info < (3,10))" >nul 2>nul
if errorlevel 1 goto python
py -3 -B -S -m app %MODE%
goto finish
:python
python -B -S -c "import sys; sys.exit(sys.version_info < (3,10))" >nul 2>nul
if errorlevel 1 goto missing
python -B -S -m app %MODE%
goto finish
:missing
echo Python 3.10 or newer is required. See README.md for instructions.
if not "%MODE%"=="meeting.json" pause
popd
exit /b 1
:finish
set "RC=%errorlevel%"
if not "%RC%"=="0" if not "%MODE%"=="meeting.json" pause
popd
endlocal & exit /b %RC%
