@echo off
setlocal
cd /d "%~dp0"
if not exist "scripts\local.py" cd /d "%USERPROFILE%\Documents\Codex\2026-12-21\new-chat\projetos-web\orfability-classifier" || exit /b 1
if not defined ORF_MODELS set "ORF_MODELS=%CD%\backend\weights"
set "PY=%CD%\.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=%CD%\..\..\orf\engine\.venv\Scripts\python.exe"
if not exist "%PY%" goto setup
"%PY%" scripts\local.py
if errorlevel 1 pause
exit /b
:setup
echo Consulte README.md para criar o ambiente Python.
pause

