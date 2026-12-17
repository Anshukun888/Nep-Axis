// Slides the customer reviews by one card every two seconds.
// It waits while someone points at them, uses the keyboard in them, touches them or has scrolled away.
{
  const EVERY = 2000,
    section = document.querySelector("#reviews"),
    slides = section?.querySelector(".slides"),
    calm = matchMedia("(prefers-reduced-motion: reduce)");
  if (slides) {
    const controls = section.querySelector(".controls"),
      pause = section.querySelector(".pause"),
      fits = () => slides.scrollWidth - slides.clientWidth < 5,
      step = () => slides.children[1].offsetLeft - slides.children[0].offsetLeft,
      move = (by) => {
        const end = slides.scrollWidth - slides.clientWidth,
          now = slides.scrollLeft;
        let to = Math.round(now / step()) * step() + by * step();
        if (by > 0 && now > end - 5) to = 0;
        if (by < 0 && now < 5) to = end;
        slides.scrollTo({ left: to, behavior: calm.matches ? "auto" : "smooth" });
      },
      setPaused = (on) => {
        pause.classList.toggle("paused", on);
        pause.setAttribute("aria-label", on ? "Play the reviews" : "Pause the reviews");
      },
      resize = () => (controls.hidden = fits());
    let onScreen = false,
      touched = 0;
    setPaused(calm.matches);
    resize();
    addEventListener("resize", resize);
    new IntersectionObserver(([e]) => (onScreen = e.isIntersecting), { threshold: 0.3 }).observe(slides);
    slides.addEventListener("touchstart", () => (touched = Date.now()), { passive: true });
    pause.addEventListener("click", () => setPaused(!pause.classList.contains("paused")));
    controls.querySelectorAll("[data-move]").forEach((b) =>
      b.addEventListener("click", () => {
        setPaused(true); // The visitor has taken over
        move(+b.dataset.move);
      }),
    );
    setInterval(() => {
      const busy = slides.matches(":hover, :focus-visible") || Date.now() - touched < 6000;
      if (onScreen && !busy && !document.hidden && !fits() && !pause.classList.contains("paused")) move(1);
    }, EVERY);
  }
}
