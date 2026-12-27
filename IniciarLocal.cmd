@echo off
setlocal
py -3.13 "%~dp0scripts\dev.py" %*
if errorlevel 1 exit /b 1
