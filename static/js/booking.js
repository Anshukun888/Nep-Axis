// Price calculator, suburb checker and booking form.
// Prices come from the database. The server works out the final price again (bookings/pricing.py).

{
  const $ = (i) => document.getElementById(i),
    D = JSON.parse($("page-data").textContent),
    cents = (s) => Math.round(s * 100),
    money = (c) =>
      "$" +
      (c / 100).toLocaleString("en-AU", {
        minimumFractionDigits: c % 100 ? 2 : 0,
        maximumFractionDigits: 2,
      }),
    plural = (n, w) => `${n} ${w}${n == 1 ? "" : "s"}`,
    picked = (n) => document.querySelector(`#calc [name=${n}]:checked`);
  const beds = $("id_bedrooms"),
    baths = $("id_bathrooms"),
    pick = $("pick"), // The type of clean in the booking form. It follows the calculator, and the other way round.
    services = [...document.querySelectorAll("#calc [name=service]")];
  pick.closest(".f").hidden = false;
  services.forEach((r) => (r.required = false)); // The list in the booking form asks for it instead

  // Calculator
  const calc = () => {
    const slug = picked("service")?.value,
      s = D.services[slug],
      quote = !s && pick.selectedOptions[0]?.dataset.url;
    if (s) pick.value = slug;
    else if (!quote) pick.value = "";
    $("bf").classList.toggle("quote", !!quote);
    $("ask").hidden = !quote;
    $("lines").hidden = !s;
    $("tot").toggleAttribute("data-empty", !s);
    $("beds").textContent = beds.value;
    $("baths").textContent = baths.value;
    if (!s) {
      $("fq").hidden = true;
      $("tot").textContent = "Choose a type of clean";
      if (quote) $("ask").href = quote;
      const o = pick.selectedOptions[0];
      $("sum").textContent = quote
        ? `${o.textContent}: from ${o.dataset.from}. Send us a message for the exact price.`
        : "Choose a type of clean to see the price.";
      return;
    }
    const b = +beds.value,
      t = +baths.value,
      L = [
        [s.name + ", base", cents(s.base)],
        [plural(b, "bedroom"), cents(s.bedroom) * b],
        [plural(t, "bathroom"), cents(s.bathroom) * t],
      ];
    $("fq").hidden = !s.repeats;
    let total = L.reduce((a, l) => a + l[1], 0);
    const f = D.frequencies[picked("frequency")?.value];
    if (s.repeats && f && +f.percent) {
      const d = Math.round((total * cents(f.percent)) / 1e6) * 100; // Whole dollars
      L.push([`${f.name}, ${+f.percent}% off`, -d]);
      total -= d;
    }
    const desc = `${s.name}, ${b} bed, ${t} bath`;
    $("tot").textContent = money(total);
    $("lines").replaceChildren(
      ...L.flatMap(([name, c]) => {
        const dt = document.createElement("dt"),
          dd = document.createElement("dd");
        dt.textContent = name;
        dd.textContent = c < 0 ? "−" + money(-c) : money(c);
        return [dt, dd];
      }),
    );
    $("sum").textContent = `${desc}: ${money(total)}`;
  };
  $("calc").addEventListener("change", (e) => {
    calc();
    if (e.target.name == "service") times();
  });
  pick.addEventListener("change", () => {
    services.forEach((r) => (r.checked = r.value == pick.value));
    calc();
    times();
  });
  $("calc").addEventListener("submit", (e) => e.preventDefault());
  // These inputs belong to the booking form, so Enter would send it too early.
  $("calc").addEventListener("keydown", (e) => {
    if (e.key == "Enter" && e.target.matches("input")) e.preventDefault();
  });
  $("calc").addEventListener("click", (e) => {
    const b = e.target.closest("[data-k]");
    if (!b) return;
    const [input, low, high] = b.dataset.k == "beds" ? [beds, 0, D.maxBedrooms] : [baths, 1, D.maxBathrooms];
    input.value = Math.min(high, Math.max(low, +input.value + +b.dataset.d));
    calc();
  });

  // Suburbs
  const run = `${plural(D.suburbs.length, "suburb")} on the regular run.`;
  $("sq").addEventListener("input", () => {
    const q = $("sq").value.trim().toLowerCase(),
      hits = q ? D.suburbs.filter((s) => s.toLowerCase().startsWith(q)) : [];
    document.querySelector("#areas .service-map")?.dispatchEvent(new CustomEvent("suburbs", { detail: hits }));
    [...$("sl").children].forEach((li) => li.classList.toggle("hit", hits.includes(li.textContent)));
    $("sr").textContent = !q
      ? run
      : hits.length
        ? `Yes, we clean in ${hits.join(", ")}.`
        : `Not on the regular run. ${D.phone ? `Call ${D.phone} and ask.` : "Contact us and ask."}`;
  });
  $("sub").addEventListener("submit", (e) => e.preventDefault());

  // Arrival windows
  const times = watchSlots({
    url: $("bf").dataset.availability,
    getService: () => picked("service")?.value,
    date: $("id_date"),
    slot: $("id_slot"),
    note: $("full"),
  });

  // On phones the floating call buttons would cover the form, so they step aside (quick-contact.css)
  new IntersectionObserver(([e]) => document.body.classList.toggle("booking", e.isIntersecting), {
    rootMargin: "-30% 0px",
  }).observe($("bf"));

  // A link from another page starts to scroll before everything above has its final height. Put it right once.
  addEventListener("load", () => {
    const settle = () => $(location.hash.slice(1))?.scrollIntoView({ behavior: "instant" });
    document.fonts.ready.then(() => requestAnimationFrame(settle));
  });

  // Send once, even after a double tap
  let sent = false;
  $("bf").addEventListener("submit", (e) => {
    if (sent) e.preventDefault();
    sent = true;
  });
  addEventListener("pageshow", () => {
    sent = false;
    calc(); // The browser may have put back older answers
    times();
    // After a mistake, go to the first field that needs fixing. Earlier than this, the jump to #book undoes it.
    const wrong = $("bf").querySelector("[aria-invalid=true]");
    (wrong?.hidden ? $("bf").querySelector(".times button") : wrong)?.focus({ preventScroll: true });
  });
}
