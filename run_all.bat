@echo off
rem ------------------------------------------------------------------
rem  run_all.bat - runs every schematic in the ltspice folder in LTspice
rem  batch mode, one after another, then checks the results.
rem
rem  Usage (double-click, or from a Command Prompt in this folder):
rem     run_all.bat            run all 15 schematics
rem     run_all.bat T2         run only the files whose name starts with T2
rem     run_all.bat all keepraw   also keep the .raw waveform files
rem
rem  Output: results\logs\<schematic>.log   LTspice log with all .meas results
rem          results\csv\<schematic>_results.csv and results\check_report.txt (needs Python)
rem  LTspice is found automatically; to override:  set LTSPICE=D:\path\LTspice.exe
rem ------------------------------------------------------------------
setlocal EnableDelayedExpansion
cd /d "%~dp0"

set "PAT=%~1"
if /i "%PAT%"=="all" set "PAT="
set "KEEPRAW=0"
if /i "%~2"=="keepraw" set "KEEPRAW=1"

set "LTS=%LTSPICE%"
if not defined LTS if exist "%ProgramFiles%\ADI\LTspice\LTspice.exe" set "LTS=%ProgramFiles%\ADI\LTspice\LTspice.exe"
if not defined LTS if exist "%LOCALAPPDATA%\Programs\ADI\LTspice\LTspice.exe" set "LTS=%LOCALAPPDATA%\Programs\ADI\LTspice\LTspice.exe"
if not defined LTS if exist "%ProgramFiles%\LTC\LTspiceXVII\XVIIx64.exe" set "LTS=%ProgramFiles%\LTC\LTspiceXVII\XVIIx64.exe"
if not defined LTS (
  echo LTspice was not found. Set its path first, for example:
  echo    set LTSPICE=C:\Program Files\ADI\LTspice\LTspice.exe
  pause
  exit /b 1
)
echo Using "%LTS%"
if not exist results\logs mkdir results\logs
set /a N=0
set /a BAD=0

for %%F in (ltspice\%PAT%*.asc) do (
  set /a N+=1
  echo [!N!] %%~nxF  started !time!
  del /q "%%~dpnF.net" "%%~dpnF.log" 2>nul
  start "" /wait "%LTS%" -netlist "%%~fF"
  if exist "%%~dpnF.net" (
    start "" /wait "%LTS%" -b "%%~dpnF.net"
  ) else (
    start "" /wait "%LTS%" -b "%%~fF"
  )
  if exist "%%~dpnF.log" (
    move /y "%%~dpnF.log" "results\logs\%%~nF.log" >nul
  ) else (
    echo     no log produced for %%~nxF
    set /a BAD+=1
  )
  del /q "%%~dpnF.net" 2>nul
  if "!KEEPRAW!"=="0" del /q "%%~dpnF.raw" "%%~dpnF.op.raw" 2>nul
)

echo.
echo Finished: !N! schematics run, !BAD! without a log. Logs are in results\logs
echo.
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY where python >nul 2>nul && set "PY=python"
if defined PY (
  %PY% tools\check_results.py
) else (
  echo Python not found: skipped the automatic check. Send the results\logs folder instead.
)
pause
