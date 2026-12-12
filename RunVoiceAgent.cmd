@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Follow the setup commands in README.md to create .venv.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -X utf8 -m voice_agent.cli run
