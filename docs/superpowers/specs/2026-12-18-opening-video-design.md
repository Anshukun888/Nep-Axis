# Opening video above the hero

## Why
The owner wants the home page to open like a clip they found: a cleaner sprays foam over the screen,
wipes it off, and scrolling then leads on. The existing house hero must stay exactly as it is, below.

## What visitors see
Changed again on 18 December 2026 at the owner's request: the film sits in a rounded card that stays in place while it plays.
- The card fills the screen below the menu. Scrolling down plays the film, scrolling up plays it backwards.
- The section is 230vh tall, and 200vh under 800 px wide. The film skips the part where the foam does not move.
- Motion: the picture settles into the card, a blue line is drawn under "Nep-Axis.", and two captions slide in and out ("Foam on", "Wipe off").
- The look follows thecleanmatch.com at the owner's request: white header and page, dark words on a light fade, and its blue (`--sky`).
- The headline, the two buttons and the gradient fade out over the first 12% of the scroll, "Scroll to clean" over the first 5%.
- "Your place is next." and "See your price, then pick a day." fade in over the last 10%, large and in the middle of the card, with no button. Then the house hero follows as a second card.
- While the house comes up it tilts flat in 3D, its words rise one after the other and the house turns into place. Then the dirt is wiped off once.
- The two parts have different buttons: prices and services in the first, before and after and suburbs in the second.
- With reduced motion the intro is one screen and the film loops. With data saver or no JavaScript there is one still picture.
- On phones and upright tablets the words sit below the cleaner's face, and a smaller square film loads.

## Rules
- Do not change `crew.js`, the house photos, or how the hero looks and works.
- Do not use the TikTok clip or any frame of it on the site, and do not commit it.
- The cleaner is AI-made. Never describe them as the real team.
- No invented claims in the headline.
- The page must work if the video is slow or fails: the still picture and buttons show first.
- Check at 390, 768 and 1440 px wide.

## Approaches
- **New AI video (chosen by the owner):** closest to the clip, but needs footage made outside this project.
- **Foam and cloth made in code:** faster to load, but has no person, so it looks less like the clip.

## Footage
Two wide CapCut AI clips, joined while foam covers the glass, saved as `static/video/opening.mp4`
(and `opening-small.mp4` and the two pictures). The top strip with the CapCut AI mark is cropped off.
Still to do: the owner checks that their CapCut plan allows business use without the mark.

## Left to the builder
Joining and compressing the clips, file formats, the exact headline, and the fade timings.
