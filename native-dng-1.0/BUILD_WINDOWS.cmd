@echo off
cd /d "%~dp0"
if "%~1"=="" (
    py -3 patch.py
) else (
    py -3 patch.py "%~1"
)
if errorlevel 1 echo Build failed. Do not install any output.
pause
