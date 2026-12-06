@echo off
REM Re-checks only the uncertain rows in matches.csv (review / not_found) with more thorough searches.
REM Nothing on your YouTube Music account is changed by this step.
cd /d "%~dp0"
chcp 65001 >nul
set PYTHONUTF8=1
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY ( python -c "import sys" >nul 2>nul && set "PY=python" )
if not defined PY ( echo Python not found. Run 1_login_and_match.bat first. & pause & exit /b 1 )
%PY% -m spotify_likes_to_ytmusic rematch
echo.
echo Finished. Open matches.csv to review the matches, then run 2_like_songs.bat.
pause
