@echo off
REM Step 2: like every song marked "ok" in matches.csv. Run this only after reviewing matches.csv.
cd /d "%~dp0"
chcp 65001 >nul
set PYTHONUTF8=1
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY ( python -c "import sys" >nul 2>nul && set "PY=python" )
if not defined PY ( echo Python not found. Run 1_login_and_match.bat first. & pause & exit /b 1 )
if not exist matches.csv ( echo matches.csv not found. Run 1_login_and_match.bat first. & pause & exit /b 1 )

%PY% -m spotify_likes_to_ytmusic like --dry-run
echo.
%PY% -m spotify_likes_to_ytmusic like
echo.
echo Finished. Check Library ^> Liked music on YouTube Music. Delete browser.json when you are done.
pause
