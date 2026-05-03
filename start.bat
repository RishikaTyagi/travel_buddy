@echo off
echo =======================================
echo     Travel Buddy Startup Script
echo =======================================
echo.

:: Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not added to your PATH.
    echo Please install Python from python.org and try again.
    pause
    exit /b
)

:: Create virtual environment if it doesn't exist
if not exist venv (
    echo [1/3] Creating virtual environment (venv)...
    python -m venv venv
) else (
    echo [1/3] Virtual environment already exists.
)

:: Activate the virtual environment
echo [2/3] Activating virtual environment and installing Flask...
call venv\Scripts\activate.bat

:: Install dependencies based on requirements.txt
python -m pip install -r requirements.txt

:: Run the application
echo [3/3] Starting Travel Buddy Server!
echo.
echo You can view the app in your browser at http://127.0.0.1:5000
echo Leave this window open while using the app.
echo -------------------------------------------------------------
python app.py

pause
