@echo off
title FRIDAY AI Assistant
echo.
echo  ============================================
echo   F R I D A Y   A I   A S S I S T A N T
echo  ============================================
echo.

:: Change to the FRIDAY project directory
cd /d "%~dp0"

:: Activate the virtual environment
if exist "env\Scripts\activate.bat" (
    call env\Scripts\activate.bat
) else (
    echo [ERROR] Virtual environment not found.
    echo Please run: python -m venv env
    echo Then run: pip install -r requirements.txt
    pause
    exit /b 1
)

echo [OK] Virtual environment activated.
echo [OK] Starting FRIDAY...
echo.

:: Run FRIDAY
python main.py

:: If FRIDAY exits, pause so you can read the output
echo.
echo FRIDAY has stopped. Press any key to close this window.
pause > nul
