// Before/after slider on the hero photo, and the 3D ring of services,
// which turns by itself (with a pause button) once it scrolls into view.

{
  const $ = (i) => document.getElementById(i),
    still = matchMedia("(prefers-reduced-motion:reduce)").matches,
    ease = (p) => p * p * (3 - 2 * p);
  const AR = 2336 / 1760,
    // Where the camera goes for each service: zoom, then centre x and y of the picture.
    WHOLE = [[1, 0.5, 0.5]],
    VIEWS = {
      "end-of-lease-cleaning": WHOLE,
      "house-cleaning": [[2, 0.335, 0.65]],
      "commercial-cleaning": [[2.15, 0.33, 0.245]],
      "disinfectant-and-deep-cleaning": [
        [2.1, 0.66, 0.25],
        [2, 0.71, 0.68],
      ],
    };
  const hero = $("ph"),
    range = $("wipe"),
    setHero = () => hero.style.setProperty("--w", 39 + range.value * 0.6 + "%");
  let stop = still;
  range.addEventListener("input", () => {
    stop = true;
    setHero();
  });
  const drag = (e) => {
    const b = hero.getBoundingClientRect();
    stop = true;
    range.value = (((e.clientX - b.left) / b.width) * 100 - 39) / 0.6;
    setHero();
  };
  hero.addEventListener("pointerdown", (e) => {
    if (e.pointerType == "mouse") e.preventDefault();
    drag(e);
  });
  hero.addEventListener("pointermove", (e) => {
    if (e.buttons) drag(e);
  });
  const MIDDLE = 50;
  range.value = still ? MIDDLE : 0;
  setHero();
  if (!still) {
    // When the house is in place it goes from dirty to half clean. It starts again each time people scroll back to it,
    // until they move the slider themselves.
    const frame = $("pic"),
      HEADER = 72;
    let raf = 0,
      played = false;
    const play = (t0) => {
      const step = (t) => {
        if (stop) return;
        const p = Math.min(1, Math.max(0, (t - t0 - 250) / 1800));
        range.value = MIDDLE * ease(p);
        setHero();
        if (p < 1) raf = requestAnimationFrame(step);
      };
      raf = requestAnimationFrame(step);
    };
    const look = () => {
      if (stop) return;
      const r = frame.getBoundingClientRect(),
        shown = Math.min(r.bottom, innerHeight) - Math.max(r.top, HEADER);
      if (shown <= 0 && played) {
        cancelAnimationFrame(raf);
        played = false;
        range.value = 0;
        setHero();
      } else if (!played && shown > 0.85 * Math.min(r.height, innerHeight - HEADER)) {
        played = true;
        play(performance.now());
      }
    };
    addEventListener("scroll", look, { passive: true });
    addEventListener("resize", look);
    look();
  }

  // The services: a ring of cards in 3D that turns by itself. The card in front wipes from dirty to clean.
  const sec = $("services"),
    ring = sec.querySelector(".ring"),
    controls = sec.querySelector(".controls"),
    pause = sec.querySelector(".pause"),
    buttons = [...$("list").children],
    TURN = 400, // The ring turns first, then the wipe starts
    HOLD = 500,
    N = buttons.length;
  const slides = [...ring.children].map((el) => ({
    el,
    card: el.querySelector(".card"),
    view: el.querySelector(".view"),
    pic: el.querySelector(".ba"),
    stops: VIEWS[el.dataset.slug] || WHOLE,
    leg: 0,
    box: {},
  }));
  let sel = 0,
    run = 0,
    paused = true,
    seen = false,
    spent = 0,
    total = 1,
    last = 0;
  const place = (s) => {
    const W = s.view.clientWidth,
      H = s.view.clientHeight,
      v = s.stops[s.leg],
      h = Math.max(H, W / AR) * v[0],
      w = h * AR,
      x = Math.min(0, Math.max(W - w, W / 2 - v[1] * w)),
      y = Math.min(0, Math.max(H - h, H / 2 - v[2] * h));
    Object.assign(s.pic.style, { width: w + "px", height: h + "px", transform: `translate(${x}px,${y}px)` });
    s.box = { l: (-x / w) * 100, r: ((W - x) / w) * 100 };
  };
  const setW = (s, v) => s.pic.style.setProperty("--w", v + "%");
  // Cards already shown stay clean. The ones still to come wait dirty.
  const arrange = () =>
    slides.forEach((s, i) => {
      const d = (i - sel + N) % N,
        pos = !d ? "on" : d == 1 ? "next" : d == N - 1 ? "prev" : "back";
      s.el.dataset.pos = pos;
      s.el.setAttribute("aria-hidden", pos != "on");
      buttons[i].setAttribute("aria-pressed", pos == "on");
      buttons[i].style.setProperty("--p", 0);
      s.card.style.removeProperty("--rx");
      s.card.style.removeProperty("--ry");
      setW(s, still || pos == "prev" ? 103 : -3);
      if (pos != "prev" && s.leg) {
        s.leg = 0;
        place(s);
      }
    });
  const play = () => {
    const id = ++run,
      s = slides[sel],
      two = s.stops.length > 1,
      a = two ? 2 : s.box.l - 3,
      b = two ? 98 : s.box.r + 3,
      T = two ? 2400 : 1600;
    s.pic.style.setProperty("--d", two ? "180deg" : "90deg");
    spent = 0;
    total = TURN + T + HOLD;
    if (still) return;
    let t0;
    const go = (t) => {
      if (id != run) return;
      t0 = t0 || t;
      const p = Math.min(1, Math.max(0, (t - t0 - TURN) / T));
      if (two && !s.leg && p > 0.4) {
        s.leg = 1;
        place(s);
      }
      setW(s, p == 1 ? 103 : a + (b - a) * (two ? p : ease(p)));
      if (p < 1) requestAnimationFrame(go);
    };
    requestAnimationFrame(go);
  };
  const choose = (i) => {
    sel = (i + N) % N;
    arrange();
    play();
  };
  const tick = (t) => {
    if (paused) return;
    if (last && seen && !document.hidden) spent += t - last;
    last = t;
    buttons[sel].style.setProperty("--p", Math.min(1, spent / total));
    if (spent >= total) choose(sel + 1);
    requestAnimationFrame(tick);
  };
  const setPaused = (on) => {
    if (on == paused) return;
    paused = on;
    sec.classList.toggle("auto", !on);
    pause.classList.toggle("paused", on);
    pause.setAttribute("aria-label", on ? "Play the services" : "Pause the services");
    ring.setAttribute("aria-live", on ? "polite" : "off");
    last = 0;
    if (!on) requestAnimationFrame(tick);
  };
  // Picking a service gives it its full turn, then the ring goes on. Only the pause button stops it.
  $("list").addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (b) choose(buttons.indexOf(b));
  });
  controls.addEventListener("click", (e) => {
    const b = e.target.closest("[data-move]");
    if (b) choose(sel + +b.dataset.move);
  });
  pause.addEventListener("click", () => setPaused(!paused));
  pause.hidden = still;
  controls.hidden = N < 2;

  // Drag or swipe to turn the ring, or press a card at the side.
  let from = null,
    moved = 0;
  const letGo = (turn) => {
    if (from === null) return;
    from = null;
    ring.classList.remove("held");
    ring.style.setProperty("--dx", 0);
    if (turn && N > 1 && Math.abs(moved) > 50) choose(sel + (moved < 0 ? 1 : -1));
  };
  ring.addEventListener("pointerdown", (e) => {
    if (e.button) return;
    from = e.clientX;
    moved = 0;
  });
  addEventListener("pointermove", (e) => {
    if (from === null) return;
    moved = e.clientX - from;
    if (still || Math.abs(moved) < 6) return;
    ring.classList.add("held");
    ring.style.setProperty("--dx", Math.max(-1, Math.min(1, moved / ring.clientWidth)));
  });
  addEventListener("pointerup", () => letGo(true));
  addEventListener("pointercancel", () => letGo(false));
  ring.addEventListener("click", (e) => {
    const i = slides.findIndex((s) => s.el.contains(e.target));
    if (Math.abs(moved) < 6 && i >= 0 && i != sel) choose(i);
  });

  const sizes = new ResizeObserver(() => slides.forEach(place));
  slides.forEach((s) => sizes.observe(s.view));
  slides.forEach(place);
  arrange();
  if (!still) {
    // The cards start as one stack and fan out when the section scrolls into view.
    sec.classList.add("rv");
    // On a mouse, the front card leans a little toward the pointer.
    if (matchMedia("(hover:hover) and (pointer:fine)").matches)
      slides.forEach((s, i) => {
        s.el.addEventListener("pointermove", (e) => {
          if (i != sel || from !== null) return;
          const r = ring.getBoundingClientRect();
          s.card.style.setProperty("--ry", ((e.clientX - r.left) / r.width - 0.5) * 12 + "deg");
          s.card.style.setProperty("--rx", (0.5 - (e.clientY - r.top) / r.height) * 7 + "deg");
        });
        s.el.addEventListener("pointerleave", () => {
          s.card.style.removeProperty("--rx");
          s.card.style.removeProperty("--ry");
        });
      });
  }
  let started = false;
  new IntersectionObserver(
    (e) => {
      seen = e[0].isIntersecting;
      if (!seen || started) return;
      started = true;
      sec.classList.add("on");
      play();
      if (!still && N > 1) setPaused(false);
    },
    { threshold: 0.3 },
  ).observe(ring);
}
