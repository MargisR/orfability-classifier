@echo off
setlocal
cd /d "%~dp0"
if not exist "scripts\local.py" cd /d "%USERPROFILE%\Documents\Codex\2026-12-21\new-chat\projetos-web\orfability-classifier" || exit /b 1
if not defined ORF_MODELS set "ORF_MODELS=%CD%\backend\weights"
if not exist "%ORF_MODELS%\Scer_All_models.pkl" if exist "C:\_ _ _ _ _ LGPP_Data\_ _ ML11\PKLs\Scer_All_models.pkl" set "ORF_MODELS=C:\_ _ _ _ _ LGPP_Data\_ _ ML11\PKLs"
set "PY=%CD%\.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=%CD%\..\..\orf\engine\.venv\Scripts\python.exe"
if not exist "%PY%" goto setup
"%PY%" scripts\local.py
if errorlevel 1 pause
exit /b
:setup
echo Consulte README.md para criar o ambiente Python.
pause

