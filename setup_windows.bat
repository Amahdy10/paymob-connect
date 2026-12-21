@echo off
setlocal
title Paymob Connect - Windows Setup

echo.
echo ==========================================
echo   Paymob Connect - Windows Setup
echo ==========================================
echo.

cd /d "%~dp0backend"
if not exist "requirements.txt" (
  echo ERROR: Could not find backend\requirements.txt.
  echo Make sure this script is in the extracted paymob-connect folder.
  pause
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo Creating Python virtual environment...
  where py >nul 2>nul
  if %errorlevel%==0 (
    py -3 -m venv .venv
  ) else (
    python -m venv .venv
  )
  if errorlevel 1 (
    echo ERROR: Python could not create the virtual environment.
    echo Install Python 3 and reopen this script.
    pause
    exit /b 1
  )
)

call ".venv\Scripts\activate.bat"
if errorlevel 1 (
  echo ERROR: Could not activate the virtual environment.
  pause
  exit /b 1
)

echo Installing backend dependencies...
python -m pip install --upgrade pip
if errorlevel 1 goto install_failed
pip install -r requirements.txt
if errorlevel 1 goto install_failed

if not exist ".env" (
  if exist "..\.env.example" (
    copy "..\.env.example" ".env" >nul
    echo.
    echo Created backend\.env from the example.
    echo Add your Paymob TEST credentials to backend\.env before testing checkout.
  ) else (
    echo WARNING: .env.example was not found. You will need to create backend\.env.
  )
)

echo.
echo Setup complete.
echo The API will start now. Keep this window open while testing.
echo Open http://127.0.0.1:8000/docs in your browser.
echo Press CTRL+C in this window to stop the server.
echo.
uvicorn app.main:app --reload
goto end

:install_failed
echo.
echo ERROR: Dependency installation failed. Copy the error above and send it to support.

:end
pause
