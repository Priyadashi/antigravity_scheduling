@echo off
echo ============================================================
echo  Campus Activewear Dashboard V2 - Dehradun Plant
echo ============================================================
echo.
echo Installing dependencies...
pip install -q -r requirements.txt

if %errorlevel% neq 0 (
    echo.
    echo ERROR: Failed to install dependencies
    echo Please run: pip install flask ortools==9.8.3296
    pause
    exit /b 1
)

echo.
echo Starting Dashboard Server...
echo.
echo Dashboard will open at: http://127.0.0.1:5001
echo.
start http://127.0.0.1:5001
python app.py

pause
