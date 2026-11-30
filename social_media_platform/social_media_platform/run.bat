@echo off
cd /d "%~dp0"
echo ==== Orbit: setting up ====
if not exist venv (
    python -m venv venv
    if errorlevel 1 goto fail
)
call venv\Scripts\activate
python -m pip install -r requirements.txt
if errorlevel 1 goto fail
python manage.py makemigrations social
if errorlevel 1 goto fail
python manage.py migrate
if errorlevel 1 goto fail
python manage.py seed_data --reset
if errorlevel 1 goto fail
python manage.py check_login
echo.
echo ==== Starting server at http://127.0.0.1:8000/  (login: priya_reddy / Pass@1234) ====
python manage.py runserver
goto end
:fail
echo.
echo *** Something failed - read the error above, then press a key. ***
pause
:end
