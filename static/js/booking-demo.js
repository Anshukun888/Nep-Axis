// Price calculator, suburb checker, booking form and the demo office page.
// DEMO ONLY: bookings are kept in localStorage. The real version posts to Django.

{
  const $ = (i) => document.getElementById(i),
    esc = (s) => String(s).replace(/[&<>"']/g, (c) => "&#" + c.charCodeAt() + ";"),
    money = (n) => "$" + Math.round(n).toLocaleString("en-AU");
  const T = {
      home: ["Home", 70, 30, 35],
      deep: ["Disinfectant and deep clean", 150, 60, 45],
      lease: ["End of lease", 190, 95, 60],
    },
    F = { once: ["Once", 0], week: ["Weekly", 15], fort: ["Fortnightly", 10], month: ["Monthly", 5] },
    X = { oven: ["Oven", 65], win: ["Inside windows", 18, 1], fridge: ["Fridge", 35] };
  const st = { beds: 2, baths: 1 };
  let total = 0,
    desc = "";
  const opt = (o, n, t, on) =>
    Object.keys(o)
      .map(
        (k) =>
          `<label><input type="${t}" name="${n}" id="${n}-${k}" value="${k}"${k == on ? " checked" : ""}><i>${o[k][0]}</i></label>`,
      )
      .join("");
  $("ty").innerHTML = opt(T, "ty", "radio", "lease");
  $("fr").innerHTML = opt(F, "fr", "radio", "once");
  $("ex").innerHTML = opt(X, "ex", "checkbox", "oven");
  const calc = () => {
    const ty = document.querySelector("[name=ty]:checked").value,
      t = T[ty],
      L = [
        [t[0] + ", base", t[1]],
        [`${st.beds} bedroom${st.beds == 1 ? "" : "s"}`, t[2] * st.beds],
        [`${st.baths} bathroom${st.baths == 1 ? "" : "s"}`, t[3] * st.baths],
      ];
    $("fq").hidden = ty != "home";
    document.querySelectorAll("[name=ex]:checked").forEach((e) => {
      const x = X[e.value];
      L.push([x[0], x[1] * (x[2] ? Math.max(1, st.beds) : 1)]);
    });
    total = L.reduce((a, l) => a + l[1], 0);
    const f = F[document.querySelector("[name=fr]:checked").value];
    if (ty == "home" && f[1]) {
      const d = Math.round((total * f[1]) / 100);
      L.push([`${f[0]}, ${f[1]}% off`, -d]);
      total -= d;
    }
    desc = `${t[0]}, ${st.beds} bed, ${st.baths} bath`;
    $("tot").textContent = money(total);
    $("beds").textContent = st.beds;
    $("baths").textContent = st.baths;
    $("lines").innerHTML = L.map(
      (l) => `<dt>${l[0]}</dt><dd>${l[1] < 0 ? "−" + money(-l[1]) : money(l[1])}</dd>`,
    ).join("");
    $("sum").textContent = `${desc}: ${money(total)}`;
    $("e1").textContent = money(total);
    $("e2").textContent = desc;
  };
  $("calc").addEventListener("change", calc);
  $("calc").addEventListener("submit", (e) => e.preventDefault());
  $("calc").addEventListener("click", (e) => {
    const b = e.target.closest("[data-k]");
    if (b) {
      const k = b.dataset.k;
      st[k] = Math.min(k == "beds" ? 6 : 4, Math.max(k == "beds" ? 0 : 1, st[k] + +b.dataset.d));
      calc();
    }
  });
  calc();
  const S =
    "Brunswick,Carlton,Coburg,Docklands,Essendon,Fitzroy,Footscray,Glen Waverley,Hawthorn,Northcote,Port Melbourne,Preston,Richmond,South Yarra,St Kilda,Sunshine,Werribee".split(
      ",",
    );
  const sub = () => {
    const q = $("sq").value.trim().toLowerCase(),
      h = q ? S.filter((s) => s.toLowerCase().startsWith(q)) : [];
    $("sl").innerHTML = S.map((s) => `<li${h.includes(s) ? ' class="hit"' : ""}>${s}</li>`).join("");
    $("sr").textContent = !q
      ? "17 suburbs on the regular run."
      : h.length
        ? `Yes, we clean in ${h.join(", ")}.`
        : "Not on the regular run. Call (03) 5550 0142 and ask.";
  };
  $("sq").addEventListener("input", sub);
  $("sub").addEventListener("submit", (e) => e.preventDefault());
  sub();
  const day = (n) => {
      const d = new Date();
      d.setDate(d.getDate() + n);
      return (
        d.getFullYear() +
        "-" +
        String(d.getMonth() + 1).padStart(2, "0") +
        "-" +
        String(d.getDate()).padStart(2, "0")
      );
    },
    show = (s) => {
      const [y, m, d] = s.split("-");
      return new Date(y, m - 1, d).toLocaleDateString("en-AU", {
        weekday: "short",
        day: "numeric",
        month: "short",
      });
    };
  $("fd").min = day(1);
  $("fd").value = day(2);
  let B = [
    {
      n: "Priya N.",
      s: "Richmond",
      p: "(03) 5550 0171",
      j: "End of lease, 2 bed, 1 bath",
      d: day(1),
      t: "7 am to 10 am",
      c: 505,
      u: "Confirmed",
    },
    {
      n: "Tom H.",
      s: "Brunswick",
      p: "(03) 5550 0186",
      j: "Home, 3 bed, 2 bath",
      d: day(1),
      t: "1 pm to 4 pm",
      c: 230,
      u: "New",
    },
    {
      n: "Mei L.",
      s: "St Kilda",
      p: "(03) 5550 0129",
      j: "Disinfectant and deep clean, 1 bed, 1 bath",
      d: day(3),
      t: "10 am to 1 pm",
      c: 255,
      u: "New",
    },
  ];
  try {
    const m = JSON.parse(localStorage.getItem("nepaxis-bookings") || "[]");
    if (Array.isArray(m)) B = B.concat(m);
  } catch {}
  const save = () => {
    try {
      localStorage.setItem("nepaxis-bookings", JSON.stringify(B.slice(3)));
    } catch {}
  };
  const rows = () => {
    const q = $("os").value.toLowerCase();
    $("figs").innerHTML =
      `<div><b>${B.filter((b) => b.u == "New").length}</b>waiting for a reply</div><div><b>${B.filter((b) => b.u == "Confirmed").length}</b>confirmed</div><div><b>${money(B.reduce((a, b) => a + (b.u == "Declined" ? 0 : +b.c), 0))}</b>total booked</div>`;
    $("rows").innerHTML =
      B.map((b, i) =>
        (b.n + b.s).toLowerCase().includes(q)
          ? `<tr><td><strong>${esc(b.n)}</strong><br>${esc(b.s)}, ${esc(b.p)}</td><td>${esc(b.j)}</td><td>${esc(show(b.d))}<br>${esc(b.t)}</td><td>${money(b.c)}</td><td><select data-i="${i}" aria-label="Status for ${esc(b.n)}">${["New", "Confirmed", "Done", "Declined"].map((u) => `<option${u == b.u ? " selected" : ""}>${u}`).join("")}</select></td></tr>`
          : "",
      ).join("") || '<tr><td colspan="5">No bookings match that search.</td></tr>';
  };
  $("os").addEventListener("input", rows);
  $("rows").addEventListener("change", (e) => {
    B[e.target.dataset.i].u = e.target.value;
    save();
    rows();
    slots();
  });
  const held = (d, t) => B.filter((b) => b.d == d && b.t == t && b.u != "Declined").length,
    slots = () => {
      const d = $("fd").value;
      [...$("ft").options].forEach((o) => {
        o.dataset.t = o.dataset.t || o.value;
        const f = held(d, o.dataset.t) >= 2;
        o.value = o.dataset.t;
        o.disabled = f;
        o.textContent = o.dataset.t + (f ? " (full)" : "");
      });
      const a = [...$("ft").options].find((o) => !o.disabled);
      if (a && ($("ft").selectedIndex < 0 || $("ft").selectedOptions[0].disabled)) a.selected = true;
      $("full").textContent = a ? "" : "This day is full. Please choose another day.";
      return !!a;
    };
  $("fd").addEventListener("change", slots);
  slots();
  $("bf").addEventListener("submit", (e) => {
    e.preventDefault();
    if (!slots()) return;
    const auto =
      desc.startsWith("Home") && S.some((x) => x.toLowerCase() == $("fs").value.trim().toLowerCase());
    B.push({
      n: $("fn").value,
      s: $("fs").value,
      p: $("fp").value,
      e: $("fe").value,
      j: desc,
      d: $("fd").value,
      t: $("ft").value,
      c: total,
      u: auto ? "Confirmed" : "New",
    });
    save();
    slots();
    $("ok").innerHTML =
      (auto ? "Booking confirmed." : "Request saved. The office confirms this type of job or suburb.") +
      ' This is a draft, so no email was sent. <a href="#office">See it in the office view</a>';
  });
  const route = () => {
    const o = location.hash == "#office",
      m = document.querySelector("main");
    if (o == $("office").hidden) {
      $("office").hidden = !o;
      m.hidden = o;
      if (o) {
        rows();
        scrollTo(0, 0);
      } else {
        const t = document.querySelector(location.hash || "#hero");
        t && t.scrollIntoView();
      }
    }
  };
  addEventListener("hashchange", route);
  route();
}
