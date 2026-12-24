@echo off
cd /d "%~dp0"
chcp 65001 >nul
py -3.12 -m venv .venv || (
  echo Install Python 3.12 first from python.org.
  pause
  exit /b 1
)
.venv\Scripts\python.exe -m pip install -r requirements.txt || (
  pause
  exit /b 1
)
echo Setup complete. Run test.bat or start.bat.
pause
