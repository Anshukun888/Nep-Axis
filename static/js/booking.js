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
    date = $("id_date"),
    slot = $("id_slot"),
    full = $("full");

  // Calculator
  const calc = () => {
    const s = D.services[picked("service")?.value];
    if (!s) return;
    const b = +beds.value,
      t = +baths.value,
      L = [
        [s.name + ", base", cents(s.base)],
        [plural(b, "bedroom"), cents(s.bedroom) * b],
        [plural(t, "bathroom"), cents(s.bathroom) * t],
      ];
    $("fq").hidden = !s.repeats;
    document.querySelectorAll("#calc [name=extras]:checked").forEach((e) => {
      const x = D.extras[e.value];
      L.push([x.name, cents(x.price) * (x.perBedroom ? Math.max(1, b) : 1)]);
    });
    let total = L.reduce((a, l) => a + l[1], 0);
    const f = D.frequencies[picked("frequency")?.value];
    if (s.repeats && f && +f.percent) {
      const d = Math.round((total * cents(f.percent)) / 1e6) * 100; // Whole dollars
      L.push([`${f.name}, ${+f.percent}% off`, -d]);
      total -= d;
    }
    const desc = `${s.name}, ${b} bed, ${t} bath`;
    $("tot").textContent = $("e1").textContent = money(total);
    $("beds").textContent = b;
    $("baths").textContent = t;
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
    $("e2").textContent = desc;
  };
  $("calc").addEventListener("change", (e) => {
    calc();
    if (e.target.name == "service") times();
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
    [...$("sl").children].forEach((li) => li.classList.toggle("hit", hits.includes(li.textContent)));
    $("sr").textContent = !q
      ? run
      : hits.length
        ? `Yes, we clean in ${hits.join(", ")}.`
        : `Not on the regular run. ${D.phone ? `Call ${D.phone} and ask.` : "Contact us and ask."}`;
  });
  $("sub").addEventListener("submit", (e) => e.preventDefault());

  // Arrival windows
  const NOTE = { full: " (full)", too_late: " (too late for this job)" };
  let asked = 0;
  const times = async () => {
    const id = ++asked,
      service = picked("service")?.value;
    let a;
    if (!service || !date.value) return;
    try {
      const r = await fetch(
        `${$("bf").dataset.availability}?${new URLSearchParams({ date: date.value, service })}`,
      );
      if (!r.ok) throw 0;
      a = await r.json();
    } catch {
      a = { failed: true, message: "", slots: [] }; // The server checks the time again when the form is sent.
    }
    if (id != asked) return;
    const state = Object.fromEntries(a.slots.map((s) => [s.id, s.status]));
    [...slot.options].forEach((o) => {
      o.dataset.t = o.dataset.t || o.textContent;
      o.disabled = !a.failed && state[o.value] != "open";
      o.textContent = o.dataset.t + (NOTE[state[o.value]] || "");
    });
    const free = [...slot.options].find((o) => !o.disabled);
    if (free && (slot.selectedIndex < 0 || slot.selectedOptions[0].disabled)) free.selected = true;
    full.textContent = a.message;
    if (a.suggestion) {
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = `Choose ${a.suggestion.label}`;
      b.addEventListener("click", () => {
        date.value = a.suggestion.date;
        date.focus();
        times();
      });
      full.append(" The next open day is " + a.suggestion.label + ". ", b);
    }
  };
  date.addEventListener("change", times);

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
    $("bf").querySelector("[aria-invalid=true]")?.focus({ preventScroll: true });
  });
}
