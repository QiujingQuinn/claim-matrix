@echo off
setlocal
cd /d "%~dp0"
if not exist "dist\qiujing_claim_matrix-0.1.0-py3-none-any.whl" (
  echo Verified wheel missing. See docs/build.md.
  goto failed
)
where py >nul 2>nul
if errorlevel 1 (
  set "PYTHON=python"
) else (
  set "PYTHON=py -3"
)
if not exist ".venv\Scripts\python.exe" (
  %PYTHON% -m venv .venv
  if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -m pip install --no-index --no-deps "dist\qiujing_claim_matrix-0.1.0-py3-none-any.whl"
if errorlevel 1 goto failed
echo Open http://127.0.0.1:8765/ in your browser. Close this window to stop.
".venv\Scripts\python.exe" -m claim_matrix ui
if errorlevel 1 goto failed
exit /b 0
:failed
echo Startup failed. Check Python 3.11+ and the README instructions.
pause
exit /b 1
