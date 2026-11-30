# Orbit — Social Media Platform (Django)

A mini social network: profiles, posts with photos, likes, comments, follows and a personalised home feed.
Backend: Python + Django. Database: SQLite. Frontend: HTML, CSS, vanilla JavaScript.

## Quick start

**Windows:** double-click `run.bat`  (or run it in a terminal)
**macOS / Linux:** `bash run.sh`

The script creates a virtual environment, installs dependencies, creates the database,
loads sample data (12 profiles, 36 posts, follows, likes, comments) and starts the server.
Open **http://127.0.0.1:8000/**

### Manual steps (if you prefer)
```
python -m venv venv
venv\Scripts\activate          # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
python manage.py makemigrations social
python manage.py migrate
python manage.py seed_data
python manage.py runserver
```

## Demo accounts
| Username | Password |
|---|---|
| priya_reddy, aarav_sharma, rohan_verma, ananya_iyer, karthik_nair, sneha_patel, vikram_singh, meera_joshi, arjun_rao, divya_menon, rahul_gupta, ishita_das | `Pass@1234` |
| admin (Django admin at `/admin/`) | `admin12345` |

You can also register your own account on the sign-up page.

## Features
- Registration, login and logout (Django authentication)
- Profile page with cover, avatar, bio, location, website, stats and a Photos tab
- Edit profile (name, email, bio, location, website, avatar and cover upload/remove)
- Create, edit and delete posts; image upload with live preview; 500-character limit
- Like / unlike (instant, no page reload) and comment / delete comment
- Follow / unfollow (instant), followers and following lists
- Home feed (your posts + people you follow), Explore feed, search for posts and people, People directory
- Hashtags and @mentions are clickable; responsive layout with mobile bottom navigation

## Project structure
```
config/            settings, root urls
social/            models, views, forms, urls, admin, seed command
templates/         base layout, pages (social/) and reusable partials (partials/)
static/            css/style.css, js/app.js
seed_assets/       sample avatars, covers and post images
tools/             generate_seed_images.py (re-creates the sample images)
media/             user uploads (created automatically)
db.sqlite3         database (created by migrate)
```

## Useful commands
- Reset sample data: `python manage.py seed_data --reset`
- Start from an empty database: delete `db.sqlite3` and the `media/` folder, then run migrate again.
