// The public header: the hamburger on phones and tablets, and the lists under "Services" and "Suburbs".
// On wide screens the mouse opens those lists through CSS (menu.css).
{
  const burger = document.querySelector("header .burger"),
    menus = [...document.querySelectorAll("header .menu")],
    isOpen = () => burger.getAttribute("aria-expanded") == "true",
    list = (menu, open) => {
      if (open) menus.forEach((other) => other != menu && list(other, false)); // One at a time
      menu.classList.toggle("open", open);
      menu.querySelector("button").setAttribute("aria-expanded", open);
    },
    // Stays closed until the mouse comes in again, even when it still points at the menu
    shut = (menu) => {
      list(menu, false);
      menu.classList.add("shut");
    },
    main = (open) => {
      burger.setAttribute("aria-expanded", open);
      if (!open) menus.forEach((menu) => list(menu, false));
    };
  const bar = document.querySelector("header.site"),
    line = () => bar.classList.toggle("moved", scrollY > 8);
  addEventListener("scroll", line, { passive: true });
  line();
  burger.addEventListener("click", () => main(!isOpen()));
  menus.forEach((menu) => {
    menu.querySelector("button").addEventListener("click", () => {
      if (menu.classList.contains("open")) return shut(menu);
      menu.classList.remove("shut");
      list(menu, true);
    });
    menu.addEventListener("mouseenter", () => {
      menu.classList.remove("shut");
      if (!isOpen()) menus.forEach((other) => other != menu && list(other, false));
    });
    menu.addEventListener("focusout", (e) => {
      if (!isOpen() && e.relatedTarget && !menu.contains(e.relatedTarget)) list(menu, false);
    });
  });
  document.querySelector("#main-menu").addEventListener("click", (e) => {
    if (!e.target.closest("a")) return;
    menus.forEach(shut);
    main(false);
  });
  document.addEventListener("click", (e) => {
    if (!e.target.closest("header")) main(false);
    else if (!isOpen()) menus.forEach((menu) => !menu.contains(e.target) && list(menu, false));
  });
  document.addEventListener("keydown", (e) => {
    if (e.key != "Escape") return;
    const inside = menus.find((menu) => menu.querySelector(".panel").contains(document.activeElement));
    if (isOpen()) burger.focus();
    else if (inside) inside.querySelector("button").focus();
    menus.filter((menu) => isOpen() || menu.matches(":hover, .open")).forEach(shut);
    main(false);
  });
}
