// The maps of the suburbs (templates/partials/service_map.html). Each one shows Australia first,
// and zooms in to Sydney and the suburbs when you scroll to it.
// The dots are small and close together, so the nearest one to the pointer is used.
// Keyboards and screen readers use the list of suburbs and the link under the map.

document.querySelectorAll(".service-map").forEach((area) => {
  const REACH = 32, // How far from a dot still counts, in pixels
    WAIT = 700, // Time to see the whole country
    ZOOM = 3800,
    FADE = 0.08, // A sharper picture appears once it is this much wider than the view
    svg = area.querySelector("svg"),
    link = area.querySelector(".pick-area"),
    dots = [...svg.querySelectorAll(".dot")],
    names = [...svg.querySelectorAll("text")], // One for each dot, in the same order
    suburbs = svg.getAttribute("viewBox").split(" ").map(Number),
    // From Australia to Sydney, each one sharper and smaller than the one before
    pictures = [...svg.querySelectorAll("image")].map((image) => ({
      image,
      box: ["x", "y", "width", "height"].map((name) => +image.getAttribute(name)),
    }));
  let zooming = false;

  // The same view, made wider or higher until it has the shape of the frame
  const fill = ([x, y, w, h]) => {
    const shape = svg.clientWidth / svg.clientHeight || 1.5,
      width = Math.max(w, h * shape),
      height = width / shape;
    return [x - (width - w) / 2, y - (height - h) / 2, width, height];
  };
  const look = (view) => {
    svg.setAttribute("viewBox", view.join(" "));
    const [x, y, w, h] = view;
    pictures.slice(1).forEach(({ image, box }) => {
      const spare = Math.min(x - box[0], y - box[1], box[0] + box[2] - x - w, box[1] + box[3] - y - h);
      image.style.opacity = Math.min(Math.max(spare / (w * FADE), 0), 1);
    });
  };

  // Writes the name next to every dot. Each name tries the places around its dot
  // and takes the one that covers the least of the other names and dots.
  const write = () => {
    const [left, top, width, height] = fill(suburbs),
      unit = width / svg.clientWidth, // One pixel of the screen, in units of the map
      size = Math.min(Math.max(svg.clientWidth / 36, 10), 14) * unit,
      high = size * 1.1,
      points = dots.map((dot) => ({ x: +dot.dataset.x, y: +dot.dataset.y })),
      marks = points.map(({ x, y }) => [x - 6 * unit, y - 6 * unit, 12 * unit, 12 * unit]),
      button = [left, top + height - 36 * unit, 36 * unit, 36 * unit], // The "i"
      shared = (a, b) =>
        Math.max(0, Math.min(a[0] + a[2], b[0] + b[2]) - Math.max(a[0], b[0])) *
        Math.max(0, Math.min(a[1] + a[3], b[1] + b[3]) - Math.max(a[1], b[1])),
      edge = 3 * unit,
      frameBox = [left + edge, top + edge, width - 2 * edge, height - 2 * edge];
    svg.style.setProperty("--name", `${size}px`);
    const places = names.map((name, n) => {
      const wide = name.getComputedTextLength() + 2 * unit,
        found = [];
      for (const [far, cost] of [[8, 0], [13, 0.12], [19, 0.3]])
        for (const [x, y] of [[1, 0], [-1, 0], [0, -1], [0, 1], [1, -1], [-1, -1], [1, 1], [-1, 1]]) {
          const gap = far * unit * (x && y ? 0.6 : 1),
            box = [
              points[n].x + x * gap + (x > 0 ? 0 : x < 0 ? -wide : -wide / 2),
              points[n].y + y * gap + (y > 0 ? 0 : y < 0 ? -high : -high / 2),
              wide,
              high,
            ],
            covers = marks.reduce((sum, mark) => sum + shared(box, mark), shared(box, button));
          found.push({ box, cost: cost + (x && y ? 0.04 : 0) + (3 * covers + 9 * (wide * high - shared(box, frameBox))) / (wide * high) });
        }
      return found.sort((a, b) => a.cost - b.cost);
    });
    const chosen = places.map((found) => found[0]),
      total = (place, n) =>
        place.cost + chosen.reduce((sum, other, i) => (i == n ? sum : sum + (4 * shared(place.box, other.box)) / (place.box[2] * high)), 0);
    for (let round = 0; round < 12; round++)
      places.forEach((found, n) => (chosen[n] = found.reduce((a, b) => (total(b, n) < total(a, n) ? b : a))));
    names.forEach((name, n) => {
      const [x, y, w, h] = chosen[n].box;
      name.setAttribute("x", x + w / 2);
      name.setAttribute("y", y + h * 0.78);
    });
    svg.classList.add("named");
  };

  // The zoom has an even speed for the eye: each moment the width shrinks by the same share
  const frame = (part) => {
    const near = fill(suburbs),
      far = fill(area.dataset.country.split(" ").map(Number)),
      share = (1 - Math.cos(Math.PI * part)) / 2,
      width = far[2] * (near[2] / far[2]) ** share,
      left = (width - near[2]) / (far[2] - near[2]);
    look(near.map((end, i) => end + (far[i] - end) * left));
  };
  const zoom = () => {
    let start;
    const step = (now) => {
      start ??= now + WAIT;
      const part = Math.min(Math.max((now - start) / ZOOM, 0), 1);
      frame(part);
      if (part < 1) return requestAnimationFrame(step);
      zooming = false;
      write();
    };
    requestAnimationFrame(step);
  };

  const near = (margin, threshold) =>
    new Promise((done) =>
      new IntersectionObserver(
        (seen, watcher) => {
          if (!seen.some((item) => item.isIntersecting)) return;
          watcher.disconnect();
          done();
        },
        { rootMargin: margin, threshold },
      ).observe(svg),
    );
  // The pictures load only when someone scrolls close to the map
  const loaded = near("800px", 0).then(() => {
    const ready = pictures.map(({ image }) => {
      const copy = new Image();
      copy.src = image.dataset.href;
      image.setAttribute("href", image.dataset.href);
      return copy.decode().catch(() => {});
    });
    return Promise.race([Promise.all(ready), new Promise((done) => setTimeout(done, 5000))]);
  });
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) document.fonts.ready.then(() => (frame(1), write()));
  else {
    zooming = true;
    frame(0);
    Promise.all([loaded, near("0px", 0.5)]).then(zoom);
  }
  new ResizeObserver(() => zooming || (frame(1), write())).observe(svg);

  const light = (found) =>
    dots.forEach((dot, n) => [dot, names[n]].forEach((part) => part.classList.toggle("on", found.includes(dot))));
  const nearest = (e) => {
    const grid = svg.getScreenCTM(),
      away = (dot) =>
        Math.hypot(dot.dataset.x * grid.a + grid.e - e.clientX, dot.dataset.y * grid.d + grid.f - e.clientY),
      best = dots.reduce((a, b) => (away(b) < away(a) ? b : a));
    return !zooming && away(best) < REACH ? best : null;
  };
  const show = (dot) => {
    light([dot]);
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
  // Pointing at a suburb in the list next to the map lights up its dot
  area
    .closest("footer, section")
    .querySelectorAll(".suburb-list a")
    .forEach((item) => {
      const dot = dots.find((other) => other.dataset.url == item.getAttribute("href"));
      if (!dot) return;
      for (const name of ["mouseenter", "focus"]) item.addEventListener(name, () => show(dot));
      for (const name of ["mouseleave", "blur"]) item.addEventListener(name, () => show(null));
    });
  // So does typing in "Check your suburb" (booking.js)
  area.addEventListener("suburbs", (e) => light(dots.filter((dot) => e.detail.includes(dot.dataset.name))));
});
