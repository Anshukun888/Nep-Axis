// Shows the arrival windows as buttons, and which of them are already booked.
// Used by the public booking form and the office form. Without JavaScript the plain list stays.
// getService() gives the chosen service. Returns a function that checks again.

const watchSlots = ({ url, getService, date, slot, note }) => {
  const NOTE = { full: "Already booked", too_late: "Too late for this job" },
    options = [...slot.options],
    box = document.createElement("div");
  let asked = 0,
    state = {},
    chosen = options.some((o) => o.defaultSelected); // The customer picked this time, so do not swap it quietly

  const name = (o) => o.textContent.trim(),
    isFree = (o) => !NOTE[state[o.value]],
    why = (o) =>
      state[o.value] == "full"
        ? `${name(o)} is already booked. Please choose another time.`
        : `${name(o)} is too late for this job. Please choose an earlier time.`;

  const buttons = options.map((o) => {
    const b = document.createElement("button"),
      small = document.createElement("small");
    b.type = "button";
    b.append(name(o), small);
    b.addEventListener("click", () => {
      if (!isFree(o)) return (note.textContent = why(o));
      chosen = true;
      o.selected = true;
      note.textContent = "";
      paint();
    });
    return b;
  });
  box.className = "times";
  box.role = "group";
  box.ariaLabel = "Arrival window";
  box.append(...buttons);
  slot.closest("label").after(box);
  slot.hidden = true;

  const paint = () => {
    options.forEach((o, i) => {
      const b = buttons[i];
      b.ariaPressed = o.selected;
      b.ariaDisabled = !isFree(o);
      b.lastChild.textContent = NOTE[state[o.value]] || "";
    });
    slot.setCustomValidity(slot.selectedIndex < 0 ? "Choose an arrival window." : "");
  };

  // The list is hidden, so the browser cannot show its own message there
  slot.addEventListener("invalid", (e) => {
    e.preventDefault();
    if ([...slot.form.elements].find((item) => item.validity?.valid === false) != slot) return;
    note.textContent ||= "Please choose an arrival window.";
    (buttons[options.findIndex(isFree)] || date).focus();
  });

  const check = async () => {
    const id = ++asked,
      service = getService();
    let a;
    if (!service || !date.value) return paint();
    try {
      const r = await fetch(`${url}?${new URLSearchParams({ date: date.value, service })}`);
      if (!r.ok) throw 0;
      a = await r.json();
    } catch {
      a = { failed: true, message: "", slots: [] }; // The server checks the time again when the form is sent.
    }
    if (id != asked) return;
    state = Object.fromEntries(a.slots.map((s) => [s.id, s.status]));
    if (!a.failed) options.forEach((o) => (state[o.value] ??= "full")); // A closed day has no windows at all
    const before = chosen && slot.selectedOptions[0];
    note.textContent = a.message;
    if (before && !isFree(before)) {
      slot.selectedIndex = -1;
      chosen = false;
      note.textContent ||= why(before);
    } else if (!chosen) {
      slot.selectedIndex = a.message ? -1 : options.findIndex(isFree);
    }
    paint();
    if (a.suggestion) {
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = `Choose ${a.suggestion.label}`;
      b.addEventListener("click", () => {
        date.value = a.suggestion.date;
        date.focus();
        check();
      });
      note.append(" The next open day is " + a.suggestion.label + ". ", b);
    }
  };
  date.addEventListener("change", check);
  return check;
};
