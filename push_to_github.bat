@echo off
echo ========================================================
echo        Uploading novawallet to your GitHub...
echo ========================================================
echo.
git add .
git commit -m "Deploy novawallet to Render"
git branch -M main
git push -u origin main
echo.
echo ========================================================
echo Done! Now go to Render and click "Manual Deploy".
echo ========================================================
pause