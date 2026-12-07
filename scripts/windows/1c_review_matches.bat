@echo off
REM Opens a page in your browser to decide the songs the tool wasn't sure about.
REM Nothing on your YouTube Music account is changed by this step.
cd /d "%~dp0"
chcp 65001 >nul
set PYTHONUTF8=1
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY ( python -c "import sys" >nul 2>nul && set "PY=python" )
if not defined PY ( echo Python not found. Run 1_login_and_match.bat first. & pause & exit /b 1 )
if not exist matches.csv ( echo matches.csv not found. Run 1_login_and_match.bat first. & pause & exit /b 1 )
echo Opening the review page in your browser...
echo Keep this window open while you review. Close it when you are done.
echo.
%PY% -m spotify_likes_to_ytmusic review
pause
