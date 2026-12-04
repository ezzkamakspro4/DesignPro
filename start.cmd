@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" py -3.14 -m venv .venv
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" manage.py migrate
if errorlevel 1 goto failed
".venv\Scripts\python.exe" manage.py setup_demo
if errorlevel 1 goto failed
".venv\Scripts\python.exe" manage.py runserver 127.0.0.1:8089
exit /b
:failed
echo Setup failed. Check Python 3.14 and internet access.
pause
exit /b 1
