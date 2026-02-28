@echo off
echo ====================================================
echo   SilentSignal - Emergency Alert System
echo ====================================================
echo.

:: Step 1: Install dependencies
echo [1/2] Installing Python dependencies...
pip install -r requirements.txt
echo.

:: Step 2: Start the Flask server
echo [2/2] Starting SilentSignal server...
echo.
echo  User App:        http://127.0.0.1:5000/
echo  Admin Dashboard: http://127.0.0.1:5000/admin
echo.
echo Press Ctrl+C to stop the server.
echo.
python app.py
pause
