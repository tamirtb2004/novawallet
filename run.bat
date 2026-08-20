@echo off
set "PATH=%USERPROFILE%\.local\bin;%PATH%"
if not exist ".venv" (
    echo [novawallet] Initializing environment...
    uv venv
    uv pip install -r requirements.txt
)
echo =======================================================
echo          novawallet - Smart Budget Tracker
echo =======================================================
echo Starting server at http://127.0.0.1:5000 ...
echo Press Ctrl+C in this window to stop the server.
echo =======================================================
uv run python app.py
pause