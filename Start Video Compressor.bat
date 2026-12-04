@echo off
cd /d "%~dp0"
set "PY=python"
where py >nul 2>nul && set "PY=py"
%PY% --version >nul 2>nul || (echo Python is not installed. Get it from https://www.python.org/downloads/ & pause & exit /b 1)
where ffmpeg >nul 2>nul || %PY% -c "import imageio_ffmpeg" 2>nul || %PY% -m pip install imageio-ffmpeg
%PY% vd.py
if errorlevel 1 pause
