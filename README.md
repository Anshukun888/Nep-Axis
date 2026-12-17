# Nep-Axis Cleaning Service website

The finished design, running on Django. The booking form saves to the database. Emails are printed in the
terminal until a Gmail app password is in `.env`.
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

## Office and admin

Fill in ADMIN_* and STAFF_* in `.env`, make the logins once, then open http://127.0.0.1:8000/office/
The owner's dashboard, with charts, the Excel export and every table to change, is at http://127.0.0.1:8000/admin/

    python manage.py create_logins

Add `--reset-passwords` to set the logins back to the passwords in `.env`.

## Emails

    python manage.py send_reminders      Emails the owner about bookings waiting 24 hours. Schedule it every hour.
    python manage.py sendtestemail you@example.com

## Pages, blog and photos

Log in at http://127.0.0.1:8000/admin/ as the owner to change the texts of the service and suburb pages, questions,
blog posts and before and after photos. Location and other hidden data are removed from every uploaded photo.

Uploads go to `media/`. Django shows them only while DEBUG is on. On the live server, Nginx must serve `/media/`
from that folder. Include the folder in your backups.

To see the error pages while building, open /preview-404/ and /preview-500/

## Where things are

    config/                        Django settings and main URLs
    website/                       App that shows the public pages
    office/                        Private pages for the owner and staff, at /office/, and the admin's dashboard and Excel export
    bookings/                      Database for bookings, prices and settings, and the owner admin
    templates/base.html            Page frame: head, header, footer
    templates/partials/            Header, footer, logo
    templates/website/home.html    Home page, made of the sections below
    templates/website/sections/    One file for each section
    templates/page.html            Frame for every other page: blue heading, then the content
    website/photos.py              Removes hidden data from uploaded photos
    static/css/                    One stylesheet for each part of the page
    static/js/showcase.js          Before/after slider and the moving home
    static/js/crew.js              The moving workers
    static/js/booking.js           Calculator, suburbs, booking form
    static/img/hero/               House photos
    static/img/services/           Home-from-above photos
    static/img/crew/               Workers cut out of the photo
    design-reference/              The approved design as one page, for comparison
    CLAUDE.md                      Project rules. Claude Code reads this by itself
    PROMPTS.md                     Prompts for the rest of the build, in order
