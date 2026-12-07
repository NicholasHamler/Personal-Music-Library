@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if not errorlevel 1 (
    py -3 main.py
) else (
    where python >nul 2>nul
    if errorlevel 1 (
        echo Python 3 was not found. Install Python 3 with Tkinter and try again.
        pause
        exit /b 1
    )
    python main.py
)
if errorlevel 1 (
    echo The application could not start or exited with an error.
    pause
    exit /b 1
)
endlocal
