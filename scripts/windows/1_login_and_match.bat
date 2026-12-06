@echo off
REM Step 1: install what's needed, log in to YouTube Music (once), and match your songs.
REM Nothing on your YouTube Music account is changed by this step.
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

echo Installing / updating ytmusicapi...
%PY% -m pip install --quiet --upgrade spotify-likes-to-ytmusic
if errorlevel 1 (
  echo Couldn't install ytmusicapi. See the message above.
  pause
  exit /b 1
)

if not exist browser.json (
  echo.
  echo ================= YouTube Music login =================
  echo 1. In Chrome, open https://music.youtube.com ^(signed in^).
  echo 2. Press F12, open the Network tab, then click Library on the page.
  echo 3. Find a request named "browse", right-click it,
  echo    Copy ^> Copy request headers.
  echo 4. Right-click in this window to paste, press Enter,
  echo    then press Ctrl+Z and Enter.
  echo =======================================================
  %PY% -c "from ytmusicapi.setup import main; main()" browser --file browser.json
  if not exist browser.json (
    echo Login didn't complete. Double-click this file to try again.
    pause
    exit /b 1
  )
)

echo.
echo Matching your liked songs on YouTube Music. This takes about 15-25 minutes.
echo You can leave it running; if it stops, double-click again and it resumes.
echo.
%PY% -m spotify_likes_to_ytmusic match YourLibrary_sorted.json
echo.
echo Finished. Go back to Claude and say "matched".
pause
