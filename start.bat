@echo off
setlocal EnableExtensions
cd /d "%~dp0"

echo ============================================
echo  Digital Visibility Analyzer - Local Start
echo ============================================
echo.

set "PYTHON_EXE="
if exist "%LocalAppData%\Programs\Python\Python312\python.exe" set "PYTHON_EXE=%LocalAppData%\Programs\Python\Python312\python.exe"
if not defined PYTHON_EXE if exist "%LocalAppData%\Programs\Python\Python313\python.exe" set "PYTHON_EXE=%LocalAppData%\Programs\Python\Python313\python.exe"
if not defined PYTHON_EXE if exist "%LocalAppData%\Programs\Python\Python311\python.exe" set "PYTHON_EXE=%LocalAppData%\Programs\Python\Python311\python.exe"
if not defined PYTHON_EXE (
  for /f "delims=" %%i in ('where python 2^>nul') do (
    echo %%i | findstr /i "WindowsApps" >nul
    if errorlevel 1 if not defined PYTHON_EXE set "PYTHON_EXE=%%i"
  )
)
if not defined PYTHON_EXE (
  echo ERROR: Python 3.11+ was not found.
  echo Install Python from https://www.python.org/downloads/ and re-run start.bat
  pause
  exit /b 1
)

where node >nul 2>&1
if errorlevel 1 (
  echo ERROR: Node.js was not found. Install Node.js 18+ from https://nodejs.org/
  pause
  exit /b 1
)

if not exist ".env" (
  echo Creating .env from .env.example ...
  copy /Y ".env.example" ".env" >nul
)

if not exist "data" mkdir "data"
if not exist "backend\reports" mkdir "backend\reports"

if not exist ".venv\Scripts\python.exe" (
  echo Creating Python virtual environment...
  "%PYTHON_EXE%" -m venv .venv
  if errorlevel 1 (
    echo ERROR: Failed to create virtual environment.
    pause
    exit /b 1
  )
)

echo Installing Python dependencies...
".venv\Scripts\python.exe" -m pip install --upgrade pip >nul
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
  echo ERROR: pip install failed.
  pause
  exit /b 1
)

echo Installing frontend dependencies...
pushd frontend
if not exist "node_modules" (
  call npm install
  if errorlevel 1 (
    echo ERROR: npm install failed.
    popd
    pause
    exit /b 1
  )
)
popd

echo Initializing database...
".venv\Scripts\python.exe" -c "import sys; sys.path.insert(0, 'backend'); from app.database.session import init_db; init_db(); print('Database ready.')"

echo.
echo Starting backend on http://localhost:8000 ...
start "DVA-Backend" /D "%~dp0backend" cmd /k ""%~dp0.venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload"

timeout /t 3 /nobreak >nul

echo Starting frontend on http://localhost:3000 ...
start "DVA-Frontend" /D "%~dp0frontend" cmd /k "npm run dev"

timeout /t 4 /nobreak >nul
start "" "http://localhost:3000"

echo.
echo Application started.
echo   Frontend: http://localhost:3000
echo   Backend:  http://localhost:8000
echo   API docs: http://localhost:8000/docs
echo.
echo Use stop.bat to shut down both services.
pause
endlocal
