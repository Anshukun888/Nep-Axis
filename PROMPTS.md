# Prompts for Claude Code

Open this folder in VS Code and start Claude Code here. It reads `CLAUDE.md` by itself.

Use the prompts in order, one at a time. After each one: run the site, click through it, then save with

    git add -A
    git commit -m "Phase 1 done"

Before phase 1, run `git init`, then those two lines, so you can always go back.

---

## Phase 1: Database and owner admin

    Read CLAUDE.md and look through the project. Then create a Django app called "bookings" with models for:
    - Service (name, slug, description, base price, price per bedroom, price per bathroom, slots needed,
      can auto-confirm, has online price, active, order)
    - Extra (name, price, charged per bedroom or not, active)
    - Frequency (name, discount percent; used for house cleaning only)
    - Suburb (name, slug, active)
    - TimeSlot (start time, end time, active)
    - DayOff (date, reason)
    - BusinessSettings (one row only: teams, auto-confirm on/off, phone, WhatsApp number, email, ABN, hours)
    - Customer (name, phone, normalised phone, email)
    - Booking (number, customer, service, bedrooms, bathrooms, extras, frequency, suburb text, date, slot,
      price breakdown, total, status, staff notes, created and updated times)
    Status is New, Confirmed, Declined, Cancelled or Done.
    Add a data migration that loads the sample services, prices, extras, discounts, suburbs and time slots
    now written in static/js/booking-demo.js.
    Set up Django admin so the owner can edit all of it, with search, filters and a useful booking list.
    Write tests. Do not change the public page yet. Show me your plan first.

## Phase 2: Real prices, suburbs and booking form

    Connect the home page to the database, following the booking rules in CLAUDE.md.
    - Services, prices, extras, discounts, suburbs and contact details come from the database.
    - The calculator still updates instantly in the browser, but the server works out the final price again.
    - Add an endpoint that returns the open slots for a date and service. The form shows full times as full,
      and for a full day it suggests the next open day.
    - The booking form posts to Django with CSRF protection, clear errors under each field,
      a hidden trap field and a simple rate limit against spam.
    - Check capacity again inside a database transaction. If the slot was just taken, say so and keep
      what the customer typed.
    - House cleaning auto-confirms by the rules. Other jobs start as New.
    - After booking, show a page with the booking number and a WhatsApp button with the number filled in.
    - Replace booking-demo.js and remove the demo office section and its link. Point the staff link to the login.
    Keep the design exactly as it is. Test double booking, big jobs that need several slots, days off and prices.

## Phase 3: Emails

    Add email for bookings. Print emails in the terminal while developing, and use Gmail SMTP when the
    settings are in .env.
    - Customer: request received, confirmed, declined, cancelled. Each has the booking number and details.
    - Owner: new booking alert with a link to it in the admin.
    - Reminder to the owner if a New booking is not answered, as a management command I can schedule.
    - The booking must be saved even if the email fails. Log the failure and show it to staff.
    Send emails only after the database save has finished. Write plain text and simple HTML versions, and tests.
    Then tell me, step by step, how the owner makes a Gmail app password.

## Phase 4: Owner dashboard

    Build a staff-only dashboard at /office/ in the same design, easy to use on a phone.
    - Bookings waiting for an answer, today's jobs and this week's jobs.
    - Buttons to confirm, decline, cancel and mark as done. Each one emails the customer when needed.
    - Booking page with customer history, "new" or "existing" label, staff notes, and a button that opens
      WhatsApp with that customer.
    - Form to add a phone booking by hand, using the same slot rules.
    - Charts with Chart.js: bookings per month, income per month (Done jobs only), new and returning customers,
      popular services, top suburbs. Show a friendly message when there is no data yet.
    - Link to Django admin for prices, suburbs, time slots and days off.
    Only logged-in staff can open any of it. Test that visitors cannot.

## Phase 5: The other pages

    Add these pages using base.html and the existing styles:
    - One page for each service, and one for each active suburb
    - About, Contact (no address or map), FAQ from the database
    - Blog with posts the owner can write in the admin
    - Privacy policy and Terms, as drafts with a clear note that the owner must have them checked
    - Friendly 404 and 500 pages
    Suburb pages must each say something useful and different. Do not copy one text and swap the name,
    and do not invent facts. Where you need information from the client, list it for me.
    Update the header and footer links, and add a WhatsApp and a call button that stay easy to reach on phones.
    Add photo upload for real before/after pictures, with location data removed from the files on upload.

## Phase 6: Google, speed and checks

    Get the site ready for real visitors.
    - Unique titles and descriptions, sitemap.xml, robots.txt, share image, canonical links, and structured data
      for a local business that lists service areas and no street address.
    - Make images lighter with WebP and smaller phone sizes, without breaking crew.js. Load the crew files only
      when needed.
    - Check keyboard use, contrast, labels and reduced motion.
    - Check every page at 390, 768 and 1440 px.
    - Review security: permissions, CSRF, rate limits, admin URL, secure cookies, HTTPS settings for live use.
    - Read the database address from .env, with SQLite as the default, so I can use PostgreSQL on my own server.
      Update the comment about this in config/settings.py.
    I will put the site online myself, so do not deploy anything.
    Run manage.py check --deploy. Give me a short list of what you fixed and what still needs me.

## When the client sends the real details

    Here are the real business details: [paste them].
    Replace every sample value listed in CLAUDE.md, update the database with a migration or a command,
    remove the "Draft site" and "Sample rates" notes, then search the whole project for leftover sample text,
    5550 numbers and .example addresses. List anything that is still missing.

## If something breaks

    This is the problem: [what you did, what you expected, what happened]. Error: [paste it].
    Find the real cause before changing anything. Fix it, add a test so it does not come back,
    and tell me in simple words what was wrong.