// Shows which arrival windows are free. Used by the public booking form and the office form.
// getService() gives the chosen service. Returns a function that checks again.

const watchSlots = ({ url, getService, date, slot, note }) => {
  const NOTE = { full: " (full)", too_late: " (too late for this job)" };
  let asked = 0;
  const check = async () => {
    const id = ++asked,
      service = getService();
    let a;
    if (!service || !date.value) return;
    try {
      const r = await fetch(`${url}?${new URLSearchParams({ date: date.value, service })}`);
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
    note.textContent = a.message;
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
