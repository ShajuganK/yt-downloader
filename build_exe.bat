@echo off
REM ==========================================================================
REM  Builds dist\YouTubeDownloader\YouTubeDownloader.exe with PyInstaller.
REM  Run from the project folder (double-click, or type build_exe.bat in VS Code's terminal).
REM ==========================================================================
cd /d "%~dp0"

if not exist .venv (
    echo Creating virtual environment...
    python -m venv .venv || (echo Python 3.10+ is required. & pause & exit /b 1)
)
call .venv\Scripts\activate.bat

echo.
echo [1/3] Installing / updating dependencies...
python -m pip install --upgrade pip >nul
pip install -U -r requirements.txt -r requirements-dev.txt || (pause & exit /b 1)

echo.
echo [2/3] Creating icon...
python tools\make_icon.py || (pause & exit /b 1)

REM Bundle Deno if you placed deno.exe in the bin folder (makes the app self-contained)
set EXTRA=
if exist bin\deno.exe (
    echo Found bin\deno.exe - it will be bundled inside the app.
    set EXTRA=--add-binary "bin\deno.exe;bin"
) else (
    echo NOTE: bin\deno.exe not found - users will need Deno or Node 22+ installed.
)

echo.
echo [3/3] Building the app with PyInstaller...
pyinstaller --noconfirm --clean --windowed ^
    --name "YouTubeDownloader" ^
    --icon "assets\icon.ico" ^
    --collect-all yt_dlp_ejs ^
    --collect-all imageio_ffmpeg ^
    --collect-submodules yt_dlp ^
    %EXTRA% ^
    main.py || (pause & exit /b 1)

echo.
echo ==========================================================================
echo  Done!  App folder: dist\YouTubeDownloader\
echo         Run it:     dist\YouTubeDownloader\YouTubeDownloader.exe
echo  Next (optional):   open installer.iss in Inno Setup and press Compile.
echo ==========================================================================
pause
