@echo off
cd /d "%~dp0"
where py >nul 2>nul && (set PY=py) || (set PY=python)
echo Installing Flask dependencies...
%PY% -m pip install -r requirements.txt || goto fail
where npm >nul 2>nul || (echo Install Node.js LTS first: https://nodejs.org/ & pause & exit /b 1)
cd frontend
call npm install || goto fail
start "GreenWatch API" cmd /k "cd /d "%~dp0" && %PY% -m flask --app app run --host 127.0.0.1 --port 5000"
timeout /t 3 /nobreak >nul
call npm run dev
exit /b 0
:fail
echo Setup failed. Review the error above.
pause
