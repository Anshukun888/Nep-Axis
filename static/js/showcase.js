// Before/after slider on the hero photo, and the moving home in the services section,
// which tours the four services by itself (with a pause button) once it scrolls into view.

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
      "commercial-cleaning": [[2.15, 0.34, 0.27]],
      "disinfectant-and-deep-cleaning": [
        [2.1, 0.66, 0.25],
        [2, 0.71, 0.68],
      ],
    };
  const buttons = [...$("list").children],
    V = buttons.map((b) => VIEWS[b.dataset.slug] || WHOLE);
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
  range.value = still ? 58 : 0;
  setHero();
  if (!still) {
    let t0;
    const go = (t) => {
      if (stop) return;
      t0 = t0 || t;
      const p = Math.min(1, Math.max(0, (t - t0 - 500) / 2800));
      range.value = 58 * ease(p);
      setHero();
      if (p < 1) requestAnimationFrame(go);
    };
    requestAnimationFrame(go);
  }
  const st = $("s2"),
    rm = $("rm"),
    sec = $("services"),
    tour = $("s2p"),
    HOLD = 2600;
  let sel = 0,
    leg = 0,
    run = 0,
    box = {},
    // The tour moves through the services by itself until someone picks one or presses pause.
    paused = still,
    seen = false,
    spent = 0,
    total = 1,
    last = 0;
  const place = () => {
    const W = st.clientWidth,
      H = st.clientHeight,
      v = (V[sel] || WHOLE)[leg],
      h = Math.max(H, W / AR) * v[0],
      w = h * AR,
      x = Math.min(0, Math.max(W - w, W / 2 - v[1] * w)),
      y = Math.min(0, Math.max(H - h, H / 2 - v[2] * h));
    Object.assign(rm.style, { width: w + "px", height: h + "px", transform: `translate(${x}px,${y}px)` });
    box = { l: (-x / w) * 100, r: ((W - x) / w) * 100 };
  };
  const setW = (v) => rm.style.setProperty("--w", v + "%");
  const play = () => {
    const id = ++run,
      two = (V[sel] || WHOLE).length > 1;
    leg = 0;
    place();
    rm.style.setProperty("--d", two ? "180deg" : "90deg");
    if (still) {
      setW(103);
      return;
    }
    const a = two ? 2 : box.l - 3,
      b = two ? 98 : box.r + 3,
      T = two ? 5200 : 2800;
    spent = 0;
    total = 1300 + T + HOLD;
    setW(a);
    let t0;
    const go = (t) => {
      if (id != run) return;
      t0 = t0 || t;
      const p = Math.min(1, Math.max(0, (t - t0 - 1300) / T));
      if (two && !leg && p > 0.4) {
        leg = 1;
        place();
      }
      setW(p == 1 ? 103 : a + (b - a) * (two ? p : ease(p)));
      if (p < 1) requestAnimationFrame(go);
    };
    requestAnimationFrame(go);
  };
  const choose = (i) => {
    sel = i;
    buttons.forEach((c, j) => {
      c.setAttribute("aria-pressed", j == i);
      c.style.setProperty("--p", 0);
    });
    play();
  };
  const setPaused = (on) => {
    paused = on;
    sec.classList.toggle("auto", !on);
    tour.classList.toggle("paused", on);
    tour.setAttribute("aria-label", on ? "Play the service tour" : "Pause the service tour");
    last = 0;
    if (!on) requestAnimationFrame(tick);
  };
  const tick = (t) => {
    if (paused) return;
    if (last && seen && !document.hidden) spent += t - last;
    last = t;
    buttons[sel].style.setProperty("--p", Math.min(1, spent / total));
    if (spent >= total) choose((sel + 1) % buttons.length);
    requestAnimationFrame(tick);
  };
  $("list").addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    if (!paused) setPaused(true);
    choose(buttons.indexOf(b));
  });
  tour.addEventListener("click", () => setPaused(!paused));
  new ResizeObserver(place).observe(st);
  place();
  setW(still ? 103 : -3);
  if (!still) {
    // Heading rises, the list slides in, and the home tips down into place.
    sec.classList.add("rv");
    tour.hidden = false;
    st.addEventListener("transitionend", (e) => {
      if (e.target == st && e.propertyName == "transform") sec.classList.add("done");
    });
    const io = new IntersectionObserver(
      (e) => {
        if (!e[0].isIntersecting) return;
        io.disconnect();
        sec.classList.add("on");
      },
      { threshold: 0.15 },
    );
    io.observe(sec);
    // On a mouse, the home leans a little toward the pointer.
    if (matchMedia("(hover:hover) and (pointer:fine)").matches) {
      st.addEventListener("pointermove", (e) => {
        if (!sec.classList.contains("done")) return;
        const r = st.getBoundingClientRect();
        st.style.setProperty("--ry", ((e.clientX - r.left) / r.width - 0.5) * 6 + "deg");
        st.style.setProperty("--rx", (0.5 - (e.clientY - r.top) / r.height) * 5 + "deg");
      });
      st.addEventListener("pointerleave", () => {
        st.style.setProperty("--rx", "0deg");
        st.style.setProperty("--ry", "0deg");
      });
    }
  }
  let started = false;
  new IntersectionObserver(
    (e) => {
      seen = e[0].isIntersecting;
      if (!seen || started) return;
      started = true;
      sec.classList.add("on");
      play();
      if (!still) setPaused(false);
    },
    { threshold: 0.3 },
  ).observe(st);
}
