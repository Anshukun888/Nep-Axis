# Nep-Axis Cleaning Service

Website and booking system for a new cleaning business in Sydney, Australia.
The design is finished and approved. The work left is the backend and the extra pages.

## Stack
- Django 5.2, templates, plain CSS and JavaScript. No React, no Tailwind, no WordPress, no build step.
- SQLite, also on the live server (PythonAnywhere free plan, which has no PostgreSQL).
- Chart.js for dashboard charts only.
- Time zone Australia/Sydney, currency AUD. Use timezone-aware dates everywhere.

## Design rules
- Keep the look. Compare with `design-reference/index.html` (serve that folder with `python -m http.server`).
- Colours are variables in `static/css/base.css`. Font: Onest.
- Do not change the numbers in `static/js/crew.js` unless asked. They match pixels in the hero photo.
- `house-*-empty.jpg` are the house photos without workers. `crew-*.webp` are the workers. Both sets belong together.
- New pages reuse `base.html` and the existing styles. Check them at 390, 768 and 1440 px wide.
- Keep keyboard access, visible focus, the pause button and the reduced-motion behaviour.

## Services
1. End of lease cleaning
2. House cleaning
3. Commercial cleaning (not in the calculator; guide prices and a quote through WhatsApp)
4. Disinfectant and deep cleaning

The owner does not do roof restoration or industrial cleaning. Both are switched off in the admin.
The owner says the other 32 types in `website.CleaningType` (office, carpet, bakery and so on) are part of these four.
Nothing is chosen for the customer in the calculator, and extras are not in it. Only staff add extras, in the office.
Only the main services are in the calculator. The other types show guide prices and go to WhatsApp for a quote.

## Booking rules
- Customers have no login. Only the owner and staff log in.
- The server works out the price again. Never trust a price sent by the browser.
- Capacity for a time slot = number of teams (a setting the owner can change).
- Only Confirmed (and Done) bookings close a time. A New one is a request: others can still ask for the same time,
  and staff see how many requests there are. The owner asked for this.
- A closed time shows "Already booked". Staff cannot confirm more jobs in a window than there are teams.
- A booking closes only the window it starts in. Bigger services take more windows (a setting on each service):
  customers cannot start them too late in the day, and staff get a warning when two jobs may overlap.
- Lock the rows and check the slot again while saving, so two people cannot take the last place.
- No past dates, no same-day bookings, no days off.
- House cleaning confirms by itself only if: the slot is free, nobody else asked for it, no longer job
  overlaps, the day is open, the suburb is on the list, and the owner's auto-confirm switch is on. Everything else starts as New and waits for the owner.
- Match returning customers by normalised phone or email. Show "existing customer" to staff only,
  never on the public site.
- Booking numbers look like NA-1024.

## Privacy and honesty
- Business has no public address. Show only "Servicing Sydney" and the suburbs.
  The footer map the owner asked for has one dot for each suburb, never an address.
- The public form asks for suburb only. Staff collect the street address after confirming.
- The suburb box suggests every Sydney suburb (`bookings/sydney_suburbs.json`). The regular run is `Suburb` in the admin.
- Customers must tick the terms box, never ticked for them. The booking keeps the date of those terms.
  Change the date in `bookings/legal.py` whenever the words of the terms or the privacy policy change.
- Never store card numbers. Never write real customer data into tests, logs or the repo.
- Do not invent reviews, customer numbers, years of experience, guarantees or germ-kill claims.
- Reviews come from `website.Review` only, in the words of a real customer who agreed. Without any, the section is hidden.
- The photos are AI-made. Do not label them as the real team or real jobs.

## Still sample data (replace when the client sends the real details)
Prices (compared with Sydney price guides in December 2026, the owner must confirm them), usual job times, the 17 suburbs, opening hours, ABN and legal name (missing), late and no-access fees ($50 and $80, in Business settings), number of teams (1, because the owner wants a time to close after one booking), the logo (draft).

## How to work
- Do one phase of `PROMPTS.md` at a time. Show a short plan before changing many files.
- Write tests for prices, slots, double booking, auto-confirm and customer matching.
- Run `python manage.py check` and `python manage.py test` before saying something is done.
- Secrets live in `.env` only. Add each new setting to `.env.example` without its value.
