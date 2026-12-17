# Nep-Axis Cleaning Service website

The finished design, running on Django. Bookings are still a demo: they stay in the visitor's browser.
The rest of the build is in `PROMPTS.md`.

## Run it

You need Python 3.10 or newer.

Windows (PowerShell):

    python -m venv .venv
    .venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    copy .env.example .env
    python manage.py migrate
    python manage.py runserver

If PowerShell blocks the second line, use Command Prompt and run `.venv\Scripts\activate.bat`.

Mac or Linux:

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    cp .env.example .env
    python manage.py migrate
    python manage.py runserver

Open http://127.0.0.1:8000

## Owner admin

Make a login once, then open http://127.0.0.1:8000/admin/

    python manage.py createsuperuser

## Where things are

    config/                        Django settings and main URLs
    website/                       App that shows the public pages
    bookings/                      Database for bookings, prices and settings, and the owner admin
    templates/base.html            Page frame: head, header, footer
    templates/partials/            Header, footer, logo
    templates/website/home.html    Home page, made of the sections below
    templates/website/sections/    One file for each section
    static/css/                    One stylesheet for each part of the page
    static/js/showcase.js          Before/after slider and the moving home
    static/js/crew.js              The moving workers
    static/js/booking-demo.js      Calculator, suburbs, booking form (demo data)
    static/img/hero/               House photos
    static/img/services/           Home-from-above photos
    static/img/crew/               Workers cut out of the photo
    design-reference/              The approved design as one page, for comparison
    CLAUDE.md                      Project rules. Claude Code reads this by itself
    PROMPTS.md                     Prompts for the rest of the build, in order
