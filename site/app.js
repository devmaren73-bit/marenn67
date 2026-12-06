(() => {
  const $ = (s) => document.querySelector(s);
  const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
  const norm = (t) => (t || "").normalize("NFD").replace(/\p{M}/gu, "").toLowerCase().replace(/[^a-z0-9 ]+/g, " ").replace(/\s+/g, " ").trim();

  const items = window.DATE.map(([cat, n, kw, jucator, staff]) => ({ cat, n, jucator, staff, hay: norm(n + " " + kw + " " + cat) }));

  function render() {
    const q = norm($("#q").value), box = $("#rez"); box.replaceChildren();
    const words = q.split(" ").filter(Boolean);
    const list = words.length ? items.filter((i) => words.every((w) => i.hay.includes(w))) : items;
    if (!list.length) { box.append(el("div", "empty", "Nicio faptă găsită pentru „" + $("#q").value + "”.")); return; }
    list.forEach((i) => {
      const c = el("article", "card");
      const h = el("div", "ch"); h.append(el("b", "", i.n), el("span", "tag", i.cat));
      const g = el("div", "grid");
      const a = el("div", "box pl"); a.append(el("small", "", "👤 JUCĂTOR"), el("strong", "", i.jucator));
      const b = el("div", "box st"); b.append(el("small", "", "🛡️ STAFF"), el("strong", "", i.staff));
      g.append(a, b); c.append(h, g); box.append(c);
    });
  }

  window.NIVELE_STAFF.forEach(([n, t]) => { const d = el("div", "nivel"); d.append(el("b", "", "NIVEL " + n), el("div", "", t)); $("#nivele").append(d); });
  $("#q").addEventListener("input", render);
  render();
})();
