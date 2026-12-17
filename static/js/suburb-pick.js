// Suggests Sydney suburbs while the customer types. Used by the booking form and the office form.
// Any other answer can still be typed. Without JavaScript it stays a plain text box.

document.querySelectorAll("form[data-suburbs]").forEach((form) => {
  const input = form.querySelector("[name=suburb]"),
    label = input.closest("label"),
    list = document.createElement("ul"),
    said = document.createElement("p"); // Read aloud by screen readers
  let all, // Loaded the first time the box is used
    shown = [],
    active = -1;

  list.id = "suburb-options";
  list.className = "suburb-options";
  list.role = "listbox";
  list.ariaLabel = "Suburbs";
  list.hidden = true;
  said.className = "suburb-said";
  said.role = "status";
  label.after(list, said);
  label.parentElement.classList.add("suburb-box");
  input.autocomplete = "off";
  input.setAttribute("role", "combobox");
  input.setAttribute("aria-autocomplete", "list");
  input.setAttribute("aria-controls", list.id);
  input.setAttribute("aria-expanded", "false");

  const load = () =>
    (all ??= fetch(form.dataset.suburbs)
      .then((r) => (r.ok ? r.json() : Promise.reject(r.status)))
      .then((d) => d.suburbs)
      .catch(() => {
        all = undefined; // Try again next time
        return [];
      }));

  const close = () => {
    list.hidden = true;
    active = -1;
    input.setAttribute("aria-expanded", "false");
    input.removeAttribute("aria-activedescendant");
  };

  const tidy = (words) =>
    words
      .toLowerCase()
      .trim()
      .replace(/[^a-z0-9]+/g, " ")
      .replace(/^saint /, "st ")
      .replace(/^mt /, "mount ");

  const choose = (suburb) => {
    input.value = suburb.name;
    said.textContent = `${suburb.name} chosen.`;
    close();
  };

  const mark = (n) => {
    list.children[active]?.setAttribute("aria-selected", "false");
    active = n;
    const item = list.children[n];
    item.setAttribute("aria-selected", "true");
    item.scrollIntoView({ block: "nearest" });
    input.setAttribute("aria-activedescendant", item.id);
  };

  const open = async () => {
    const suburbs = await load(),
      q = tidy(input.value);
    if (document.activeElement != input) return;
    shown = q ? suburbs.filter((s) => tidy(s.name).startsWith(q) || s.postcode.startsWith(q)) : [];
    close();
    if (!shown.length) {
      said.textContent = q && suburbs.length ? "No Sydney suburb starts like this. You can still send it." : "";
      return;
    }
    list.replaceChildren(
      ...shown.map((s, n) => {
        const li = document.createElement("li"),
          name = document.createElement("span"),
          more = document.createElement("small");
        li.id = `suburb-${n}`;
        li.role = "option";
        li.ariaSelected = "false";
        name.textContent = s.name;
        more.textContent = [s.postcode, s.ours ? "Regular run" : ""].filter(Boolean).join(" · ");
        li.append(name, " ", more);
        li.addEventListener("click", () => choose(s));
        return li;
      }),
    );
    list.hidden = false;
    list.scrollTop = 0;
    input.setAttribute("aria-expanded", "true");
    said.textContent = `${shown.length} suburb${shown.length == 1 ? "" : "s"}. Use the arrow keys to choose.`;
  };

  input.addEventListener("focus", load);
  input.addEventListener("input", open);
  input.addEventListener("blur", close);
  list.addEventListener("mousedown", (e) => e.preventDefault()); // Keeps the typing place in the box
  input.addEventListener("keydown", async (e) => {
    const down = e.key == "ArrowDown";
    if (down || e.key == "ArrowUp") {
      e.preventDefault();
      if (list.hidden) await open();
      if (!list.hidden) mark((active + (down ? 1 : active < 0 ? 0 : -1) + shown.length) % shown.length);
    } else if (e.key == "Enter" && !list.hidden) {
      e.preventDefault(); // Enter closes the list here. It does not send the form.
      if (active < 0) close();
      else choose(shown[active]);
    } else if (e.key == "Escape" && !list.hidden) {
      e.preventDefault();
      close();
    }
  });
});
