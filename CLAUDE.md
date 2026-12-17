# Nep-Axis Cleaning Service

Website and booking system for a new cleaning business in Melbourne, Australia.
The design is finished and approved. The work left is the backend and the extra pages.

## Stack
- Django 5.2, templates, plain CSS and JavaScript. No React, no Tailwind, no WordPress, no build step.
- SQLite while building, PostgreSQL on the live server.
- Chart.js for dashboard charts only.
- Time zone Australia/Melbourne, currency AUD. Use timezone-aware dates everywhere.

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
3. Commercial cleaning (no online price; quote through WhatsApp)
4. Disinfectant and deep cleaning

## Booking rules
- Customers have no login. Only the owner and staff log in.
- The server works out the price again. Never trust a price sent by the browser.
- Capacity for a time slot = number of teams (a setting the owner can change).
- New and Confirmed bookings hold a place. Declined and Cancelled ones free it.
- Bigger services can use more than one slot in a row (a setting on each service).
- Lock the rows and check the slot again while saving, so two people cannot take the last place.
- No past dates, no same-day bookings, no days off.
- House cleaning confirms by itself only if: the slot is free, the day is open, the suburb is on the list,
  and the owner's auto-confirm switch is on. Everything else starts as New and waits for the owner.
- Match returning customers by normalised phone or email. Show "existing customer" to staff only,
  never on the public site.
- Booking numbers look like NA-1024.

## Privacy and honesty
- Business has no public address. Show only "Servicing Melbourne" and the suburbs. No map.
- The public form asks for suburb only. Staff collect the street address after confirming.
- Never store card numbers. Never write real customer data into tests, logs or the repo.
- Do not invent reviews, customer numbers, years of experience, guarantees or germ-kill claims.
- The photos are AI-made. Do not label them as the real team or real jobs.

## Still sample data (replace when the client sends the real details)
Prices, the 17 suburbs, opening hours, phone (03) 5550 0142, hello@nepaxis.example,
WhatsApp number (missing), ABN (missing), number of teams (assumed 2), the logo (draft).

## How to work
- Do one phase of `PROMPTS.md` at a time. Show a short plan before changing many files.
- Write tests for prices, slots, double booking, auto-confirm and customer matching.
- Run `python manage.py check` and `python manage.py test` before saying something is done.
- Secrets live in `.env` only. Add each new setting to `.env.example` without its value.
