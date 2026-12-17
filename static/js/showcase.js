// Before/after slider on the hero photo, and the moving home in the services section.

{
  const $ = (i) => document.getElementById(i),
    still = matchMedia("(prefers-reduced-motion:reduce)").matches,
    ease = (p) => p * p * (3 - 2 * p);
  const AR = 2336 / 1760,
    V = [
      [
        "End of lease cleaning",
        "The whole home: floors, kitchen, bathroom, windows and marks on the walls, ready for the inspection.",
        [[1, 0.5, 0.5]],
      ],
      [
        "House cleaning",
        "Dusting, floors, kitchen and bathroom on a weekly, fortnightly or monthly visit.",
        [[2, 0.335, 0.65]],
      ],
      [
        "Commercial cleaning",
        "Desks, floors and shared kitchens, before opening or after close.",
        [[2.15, 0.34, 0.27]],
      ],
      [
        "Disinfectant and deep cleaning",
        "A full scrub of the kitchen, bathroom and hard-to-reach spots, then disinfectant on benches, handles, taps and switches.",
        [
          [2.1, 0.66, 0.25],
          [2, 0.71, 0.68],
        ],
      ],
    ];
  $("list").innerHTML = V.map(
    (v, i) =>
      `<button type="button" data-i="${i}" aria-pressed="${!i}"><b>${v[0]}</b><span>${v[1]}</span></button>`,
  ).join("");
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
    rm = $("rm");
  let sel = 0,
    leg = 0,
    run = 0,
    box = {};
  const place = () => {
    const W = st.clientWidth,
      H = st.clientHeight,
      v = V[sel][2][leg],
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
      two = V[sel][2].length > 1;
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
  $("list").addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    sel = +b.dataset.i;
    [...$("list").children].forEach((c) => c.setAttribute("aria-pressed", c == b));
    play();
  });
  new ResizeObserver(place).observe(st);
  place();
  setW(still ? 103 : -3);
  const io = new IntersectionObserver(
    (e) => {
      if (e[0].isIntersecting) {
        io.disconnect();
        play();
      }
    },
    { threshold: 0.35 },
  );
  io.observe(st);
}
