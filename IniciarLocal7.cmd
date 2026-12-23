@echo off
setlocal
cd /d "%~dp0"
if not exist "scripts\local.py" cd /d "%USERPROFILE%\Documents\Codex\2026-12-21\new-chat\projetos-web\orfability-classifier" || exit /b 1
set "PY=%CD%\.venv\Scripts\python.exe"
if exist "%PY%" goto run
if exist "..\..\orf\engine\.venv\Scripts\python.exe" (
 set "PY=%CD%\..\..\orf\engine\.venv\Scripts\python.exe"
 goto run
)
echo Criando ambiente para ORFability Local 7...
where py >nul 2>nul
if errorlevel 1 (
 python -c "import sys; assert sys.version_info[:2]==(3,13)" || goto fail
 python -m venv .venv || goto fail
) else (
 py -3.13 -m venv .venv || goto fail
)
:install
"%PY%" -m pip install -r backend\requirements.txt || goto fail
:run
"%PY%" -c "import Bio, pandas, numpy, scipy, sklearn, lightgbm, catboost, xgboost" 2>nul
if errorlevel 1 goto missing
"%PY%" scripts\local.py --seven
if errorlevel 1 goto fail
exit /b 0
:missing
if defined RETRY goto fail
set "RETRY=1"
goto install
:fail
echo Confira Python 3.13, dependencias e arquivos em backend\weights7.
pause
exit /b 1
