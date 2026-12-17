// The map in the footer. It shows Australia first and zooms in to the suburbs when you scroll to it.
// The dots are small and close together, so the nearest one to the pointer is used.
// Keyboards and screen readers use the list of suburbs and the link under the map.
{
  const REACH = 32, // How far from a dot still counts, in pixels
    WAIT = 500, // Time to see the whole country
    ZOOM = 2200,
    area = document.querySelector("#service-map"),
    svg = area.querySelector("svg"),
    link = area.querySelector(".pick-area"),
    dots = [...svg.querySelectorAll(".dot")],
    suburbs = svg.getAttribute("viewBox"),
    far = area.dataset.country.split(" ").map(Number),
    near = suburbs.split(" ").map(Number);
  let zooming = false;

  const nearest = (e) => {
    const grid = svg.getScreenCTM(),
      away = (dot) =>
        Math.hypot(dot.dataset.x * grid.a + grid.e - e.clientX, dot.dataset.y * grid.d + grid.f - e.clientY),
      best = dots.reduce((a, b) => (away(b) < away(a) ? b : a));
    return !zooming && away(best) < REACH ? best : null;
  };
  const show = (dot) => {
    dots.forEach((other) => other.classList.toggle("on", other == dot));
    svg.classList.toggle("found", !!dot);
    link.textContent = dot ? `See cleaning in ${dot.dataset.name}` : link.dataset.text;
    link.href = dot ? dot.dataset.url : area.dataset.all;
  };
  svg.addEventListener("pointermove", (e) => e.pointerType == "mouse" && show(nearest(e)));
  svg.addEventListener("pointerleave", (e) => e.pointerType == "mouse" && show(null));
  // A click opens the suburb. A finger first picks the dot, and the link under the map opens it.
  svg.addEventListener("click", (e) => {
    const dot = nearest(e);
    show(dot);
    if (dot && e.pointerType == "mouse") location.href = dot.dataset.url;
  });
  // Pointing at a suburb in the list lights up its dot
  document.querySelectorAll("footer .suburb-list a").forEach((item) => {
    const dot = dots.find((other) => other.dataset.url == item.getAttribute("href"));
    if (!dot) return;
    for (const name of ["mouseenter", "focus"]) item.addEventListener(name, () => show(dot));
    for (const name of ["mouseleave", "blur"]) item.addEventListener(name, () => show(null));
  });

  // The zoom has an even speed for the eye: each moment the width shrinks by the same share
  const frame = (part) => {
    const share = part < 0.5 ? 2 * part * part : 1 - 2 * (1 - part) * (1 - part),
      width = far[2] * (near[2] / far[2]) ** share,
      left = (width - near[2]) / (far[2] - near[2]);
    svg.setAttribute("viewBox", near.map((end, i) => end + (far[i] - end) * left).join(" "));
  };
  const zoom = () => {
    let start;
    const step = (now) => {
      start ??= now + WAIT;
      const part = Math.min(Math.max((now - start) / ZOOM, 0), 1);
      if (part < 1) {
        frame(part);
        return requestAnimationFrame(step);
      }
      svg.setAttribute("viewBox", suburbs);
      svg.classList.remove("zooming");
      zooming = false;
    };
    requestAnimationFrame(step);
  };
  if (!matchMedia("(prefers-reduced-motion: reduce)").matches) {
    zooming = true;
    svg.classList.add("zooming");
    frame(0);
    new IntersectionObserver(
      (seen, watcher) => {
        if (!seen.some((item) => item.isIntersecting)) return;
        watcher.disconnect();
        zoom();
      },
      { threshold: 0.4 },
    ).observe(svg);
  }
}
