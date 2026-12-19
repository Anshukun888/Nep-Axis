// The intro. Scrolling plays the foam film, forwards and backwards, while its card stays in place (see opening.css).
// With reduced motion the film plays in a loop instead. With data saver only the still picture shows.
{
  const box = document.getElementById("opening"),
    stage = box.querySelector(".stage"),
    film = box.querySelector("video"),
    calm = matchMedia("(prefers-reduced-motion: reduce)"),
    TOP = 72; // Height of the header
  const clamp = (v) => Math.min(1, Math.max(0, v));

  const house = document.getElementById("hero"),
    smooth = (v) => v * v * (3 - 2 * v);
  const passed = () => {
    const seen = innerHeight - box.getBoundingClientRect().bottom, // How much of the house is on the screen
      rise = calm.matches ? 1 : clamp(seen / Math.min(house.offsetHeight, innerHeight - TOP));
    box.classList.toggle("past", seen > 10); // The WhatsApp button gets small (quick-contact.css)
    house.classList.toggle("rising", rise < 0.995);
    house.style.setProperty("--rise", smooth(rise).toFixed(4));
    house.style.setProperty("--in", smooth(clamp((rise - 0.25) / 0.7)).toFixed(4));
  };
  addEventListener("scroll", passed, { passive: true });
  addEventListener("resize", passed);
  calm.addEventListener("change", passed);
  passed();

  if (navigator.connection?.saveData) box.classList.add("still");
  else {
    let goal = 0, // Where the scroll is in the section, 0 to 1
      now = -1, // Where the film is. It follows softly. -1 = not started.
      asked = 0, // When the film was last told to jump
      raf = 0;

    // Nothing moves while the foam covers the glass, so the film skips those seconds
    const CUT = [3.8, 4.4];
    const moment = (part) => {
      const t = part * (film.duration - 0.05 - CUT[1] + CUT[0]); // The very last moment can come out blank
      return t < CUT[0] ? t : t + CUT[1] - CUT[0];
    };
    // 0 to 1 and back to 0 while the scroll goes from a to b
    const during = (a, b) => Math.min(goal - a, b - goal) / 0.05;

    // The still picture has the pose of the first moment of the film, so one fades into the other.
    // The film waits on that moment for the first 2% of the scroll.
    const FADE = 0.02;
    const ready = () => film.parentElement.classList.contains("ready"); // A first frame has loaded
    const still = (v) => box.style.setProperty("--still", clamp(v).toFixed(3));

    // On slow mobile data the film goes only as far as it has loaded. Jumping past that would freeze it.
    // Once scrolling has stopped it may jump and wait.
    const loaded = (time) => {
      if (now == goal || film.networkState != film.NETWORK_LOADING) return time; // All here, or the browser waits to be asked for more
      for (let i = 0; i < film.buffered.length; i++)
        if (film.buffered.start(i) <= film.currentTime + 0.1 && film.currentTime <= film.buffered.end(i))
          return Math.min(time, Math.max(film.currentTime, film.buffered.end(i) - 0.1));
      return time;
    };

    const follow = () => {
      raf = 0;
      if (calm.matches || !film.readyState) return;
      now = now < 0 ? goal : now + (goal - now) * 0.12; // A page opened halfway starts there
      if (Math.abs(goal - now) < 0.0005) now = goal;
      const time = loaded(moment(Math.max(0, now - FADE) / (1 - FADE))),
        late = Math.abs(film.currentTime - time) > 0.01;
      // Some browsers lose a jump now and then, so after a second it asks again
      if (late && (!film.seeking || performance.now() - asked > 1000)) {
        film.currentTime = time;
        asked = performance.now();
      }
      // Not readyState: that drops during every jump, so the picture would stay while a finger scrolls
      if (ready()) still(1 - now / FADE);
      if (now != goal || late) go();
    };
    const go = () => (raf ||= requestAnimationFrame(follow));

    const scroll = () => {
      const r = box.getBoundingClientRect(),
        set = (name, v) => box.style.setProperty(name, clamp(v).toFixed(3));
      goal = calm.matches ? 0 : clamp((TOP - r.top) / (r.height - stage.offsetHeight));
      if (goal > 0.998) goal = 1; // Scrolling can stop a fraction of a pixel short
      set("--words", 1 - goal / 0.12);
      set("--hint", 1 - goal / 0.05);
      set("--foam", during(0.16, 0.44));
      set("--wipe", during(0.5, 0.84));
      set("--end", (goal - 0.9) / 0.1);
      box.classList.toggle("away", goal >= 0.12);
      box.classList.toggle("done", goal > 0.9);
      go();
    };

    const start = () => {
      film.loop = calm.matches;
      // iPhones show and seek a film only after it has really started once, so the pause waits for that
      Promise.resolve(film.play())
        .then(() => calm.matches || film.pause())
        .catch(() => {}); // Not allowed, such as in low power mode: the picture stays until a touch
      scroll();
    };

    film.addEventListener("loadedmetadata", start);
    film.addEventListener("loadeddata", () => {
      film.parentElement.classList.add("ready");
      if (calm.matches) still(0);
      else go();
    });
    film.addEventListener("seeked", go);
    film.addEventListener("progress", go);
    // A phone that refused to start the film by itself allows it after a touch
    addEventListener("touchend", () => film.paused && film.readyState && !ready() && start(), { passive: true });
    calm.addEventListener("change", () => {
      if (!film.readyState) return;
      if (calm.matches) still(0);
      start();
    });
    addEventListener("scroll", scroll, { passive: true });
    addEventListener("resize", scroll);
    const small = matchMedia("(max-width: 799px), (max-aspect-ratio: 1/1)").matches;
    film.src = small ? film.dataset.small : film.dataset.wide;
    scroll();
  }
}
