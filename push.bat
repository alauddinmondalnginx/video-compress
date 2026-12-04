@echo off
cd /d "%~dp0video-compress"
if not exist .git git init
git add .
git commit -m "first commit"
git branch -M main
git remote get-url origin >nul 2>nul || git remote add origin https://github.com/alauddinmondalnginx/video-compress.git
git push -u origin main
pause
