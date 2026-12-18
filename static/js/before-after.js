// Before and after pictures: drag or use the slider. When the section scrolls into view,
// each picture wipes from dirty to half clean by itself, and on a mouse it leans toward the pointer.
{
  const sec = document.getElementById("before-after");
  if (sec) {
    const still = matchMedia("(prefers-reduced-motion:reduce)").matches,
      tilt = !still && matchMedia("(hover:hover) and (pointer:fine)").matches,
      ease = (p) => p * p * (3 - 2 * p),
      cards = [...sec.querySelectorAll(".cmp")];
    const items = cards.map((card) => {
      const frame = card.querySelector(".frame"),
        ba = card.querySelector(".ba"),
        range = card.querySelector("input"),
        item = { touched: false };
      // The slider says how much is clean: 0 shows all "before", 100 all "after".
      const set = (v) => {
        range.value = v;
        frame.style.setProperty("--w", v + "%");
        ba.style.setProperty("--w", v + "%");
      };
      item.set = set;
      range.addEventListener("input", () => {
        item.touched = true;
        set(+range.value);
      });
      const drag = (e) => {
        const r = frame.getBoundingClientRect();
        item.touched = true;
        set(Math.min(100, Math.max(0, ((e.clientX - r.left) / r.width) * 100)));
      };
      frame.addEventListener("pointerdown", (e) => {
        if (e.pointerType == "mouse") e.preventDefault();
        drag(e);
      });
      frame.addEventListener("pointermove", (e) => {
        if (e.buttons) drag(e);
        if (!tilt) return;
        const r = frame.getBoundingClientRect();
        frame.style.setProperty("--ry", ((e.clientX - r.left) / r.width - 0.5) * 7 + "deg");
        frame.style.setProperty("--rx", (0.5 - (e.clientY - r.top) / r.height) * 6 + "deg");
      });
      frame.addEventListener("pointerleave", () => {
        frame.style.setProperty("--rx", "0deg");
        frame.style.setProperty("--ry", "0deg");
      });
      set(still ? 50 : 0);
      return item;
    });
    if (!still) {
      sec.classList.add("rv");
      const io = new IntersectionObserver(
        (e) => {
          if (!e[0].isIntersecting) return;
          io.disconnect();
          sec.classList.add("on");
          // Wipe each picture to half clean, the second a little after the first.
          items.forEach((item, i) => {
            let t0;
            const go = (t) => {
              if (item.touched) return;
              t0 = t0 || t;
              const p = Math.min(1, Math.max(0, (t - t0 - 700 - i * 350) / 2200));
              item.set(50 * ease(p));
              if (p < 1) requestAnimationFrame(go);
            };
            requestAnimationFrame(go);
          });
        },
        { threshold: 0.3 },
      );
      io.observe(sec);
    }
  }
}
