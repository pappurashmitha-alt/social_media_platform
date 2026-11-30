#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
echo "==== Orbit: setting up ===="
if [ ! -d venv ]; then python3 -m venv venv; fi
source venv/bin/activate
python -m pip install -r requirements.txt
python manage.py makemigrations social
python manage.py migrate
python manage.py seed_data --reset
python manage.py check_login
echo
echo "==== Starting server at http://127.0.0.1:8000/  (login: priya_reddy / Pass@1234) ===="
python manage.py runserver
