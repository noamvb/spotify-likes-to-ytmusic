@echo off
REM Step 1: install the tool, log in to YouTube Music (once), and match your songs.
REM Nothing on your YouTube Music account is changed by this step.
REM Put this file in the same folder as YourLibrary.json from your Spotify data export.
cd /d "%~dp0"
chcp 65001 >nul
set PYTHONUTF8=1

set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY (
  python -c "import sys" >nul 2>nul && set "PY=python"
)
if not defined PY (
  echo Python isn't installed. Install it from https://www.python.org/downloads/
  echo ^(tick "Add python.exe to PATH" during setup^), then double-click this file again.
  pause
  exit /b 1
)

if not exist YourLibrary.json (
  echo YourLibrary.json isn't in this folder.
  echo Copy it here from your Spotify data export ^(the "Account data" zip^), then double-click this file again.
  pause
  exit /b 1
)

echo Installing / updating spotify-likes-to-ytmusic...
%PY% -m pip install --quiet --upgrade https://github.com/noamvb/spotify-likes-to-ytmusic/archive/refs/heads/main.zip
if errorlevel 1 (
  echo Couldn't install spotify-likes-to-ytmusic. See the message above.
  pause
  exit /b 1
)

if not exist browser.json (
  echo.
  echo Right-click in this window to paste.
  %PY% -m spotify_likes_to_ytmusic login
  if not exist browser.json (
    echo Login didn't complete. Double-click this file to try again.
    pause
    exit /b 1
  )
)

echo.
echo Matching your liked songs on YouTube Music. This takes about 15-25 minutes per 1000 songs.
echo You can leave it running; if it stops, double-click again and it resumes.
echo.
%PY% -m spotify_likes_to_ytmusic match YourLibrary.json
echo.
echo Finished. Open matches.csv to review the matches, or run 1b_recheck_uncertain.bat first.
pause
