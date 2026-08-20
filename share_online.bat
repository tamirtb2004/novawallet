@echo off
set "PATH=%USERPROFILE%\.local\bin;%PATH%"
echo ========================================================
echo        novawallet - Instant Online Publisher
echo ========================================================
echo.
echo 1. Starting your novawallet server locally...
start /b "" uv run python app.py >nul 2>&1
timeout /t 2 /nobreak >nul

echo 2. Generating your public internet link...
echo --------------------------------------------------------
echo COPY AND SHARE THE URL SHOWN BELOW WITH ANYONE:
echo --------------------------------------------------------
echo.
ssh -o StrictHostKeyChecking=no -R 80:localhost:5000 a.pinggy.io
pause