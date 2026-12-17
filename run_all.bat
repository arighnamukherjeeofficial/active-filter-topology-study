@echo off
rem ------------------------------------------------------------------
rem  run_all.bat - runs every schematic of the study in LTspice batch
rem  mode, one after another, with no manual steps.
rem
rem  Usage (double-click, or from a Command Prompt in this folder):
rem     run_all.bat            run all 32 schematics
rem     run_all.bat 3          run only step 3 (folder 3_Noise)
rem     run_all.bat 5 keepraw  run step 5 and keep the .raw waveform files
rem
rem  Output: batch_run\logs\<schematic>.log   (LTspice log, all .meas results)
rem          batch_run\csv\<schematic>_results.csv and
rem          batch_run\check_report.txt       (if Python is installed)
rem  LTspice location: found automatically; to override, set LTSPICE first:
rem     set LTSPICE=D:\Tools\LTspice\LTspice.exe
rem ------------------------------------------------------------------
setlocal EnableDelayedExpansion
cd /d "%~dp0"

set "STEP=%~1"
if /i "%STEP%"=="all" set "STEP="
if not defined STEP set "STEP=1 2 3 4 5"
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

if not exist batch_run\logs mkdir batch_run\logs
set /a N=0
set /a BAD=0

for %%S in (%STEP%) do for /d %%D in (%%S_*) do (
  for /r "%%D" %%F in (*.asc) do (
    set /a N+=1
    echo [!N!] %%~nxF  started !time!
    del /q "%%~dpnF.net" "%%~dpnF.log" 2>nul
    rem 1. schematic -^> netlist   2. netlist -^> batch simulation
    start "" /wait "%LTS%" -netlist "%%F"
    if exist "%%~dpnF.net" (
      start "" /wait "%LTS%" -b "%%~dpnF.net"
    ) else (
      start "" /wait "%LTS%" -b "%%F"
    )
    if exist "%%~dpnF.log" (
      move /y "%%~dpnF.log" "batch_run\logs\%%~nF.log" >nul
    ) else (
      echo     no log produced for %%~nxF
      set /a BAD+=1
    )
    del /q "%%~dpnF.net" 2>nul
    if "!KEEPRAW!"=="0" del /q "%%~dpnF.raw" "%%~dpnF.op.raw" 2>nul
  )
)

echo.
echo Finished: !N! schematics run, !BAD! without a log. Logs are in batch_run\logs
echo.

set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY where python >nul 2>nul && set "PY=python"
if defined PY (
  %PY% 7_Validation_Scripts\check_batch_run.py
  echo Report saved to batch_run\check_report.txt
) else (
  echo Python not found: skipped the automatic comparison.
  echo The results are in the .log files in batch_run\logs
)
pause
