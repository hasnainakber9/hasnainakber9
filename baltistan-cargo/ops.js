(function () {
  const { rates, brand } = window.BC_CONFIG;
  const KEY = "bc-ops-v1";
  const $ = (id) => document.getElementById(id);
  const today = () => new Date().toLocaleDateString("en-CA"); // YYYY-MM-DD in local time

  const defaults = () => ({
    bookings: [],
    loads: [],
    // Placeholder costs from the planning model. Change them in Settings once you have real quotes.
    costs: { buy: { up: 30, down: 15 }, handlingPerKg: 3, lossPct: 0.02, fixedMonthly: 75000 },
  });

  function clean(data) {
    const base = defaults();
    if (!data || typeof data !== "object") return base;
    return {
      bookings: Array.isArray(data.bookings) ? data.bookings : [],
      loads: Array.isArray(data.loads) ? data.loads : [],
      costs: { ...base.costs, ...(data.costs || {}), buy: { ...base.costs.buy, ...(data.costs?.buy || {}) } },
    };
  }

  let state;
  let saveFailed = false;
  try {
    state = clean(JSON.parse(localStorage.getItem(KEY)));
  } catch {
    state = defaults();
  }

  function save() {
    try {
      localStorage.setItem(KEY, JSON.stringify(state));
      saveFailed = false;
    } catch {
      saveFailed = true;
    }
    render();
  }

  // Tiny DOM builder: text always goes in as text, never as HTML.
  function h(tag, attrs, ...kids) {
    const el = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (k === "class") el.className = v;
      else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
      else if (v === true) el.setAttribute(k, "");
      else if (v !== false && v != null) el.setAttribute(k, v);
    }
    el.append(...kids.flat().filter((k) => k != null && k !== false));
    return el;
  }
  const select = (options, value, onchange, label) => {
    const el = h("select", { "aria-label": label, onchange: (e) => onchange(e.target.value) },
      options.map(([v, text]) => h("option", { value: v }, text)));
    el.value = value ?? "";
    return el;
  };

  // Bookings saved before receiver details existed have no delivery flag: then an address meant door delivery.
  const isDoor = (b) => b.delivery ?? !!b.deliveryAddress;
  const price = (b) => BC.quote({ dir: b.dir, kg: b.kg, cod: b.cod, pickup: !!b.pickupAddress, delivery: isDoor(b) }, rates);
  const isOpen = (b) => b.status !== "Delivered" || !b.paid || (BC.num(b.cod) > 0 && !b.codRemitted);
  const loadName = (l) => `${l.dir === "up" ? "Up" : "Down"} · ${l.date}${l.trucker ? " · " + l.trucker : ""}`;
  const wa = (phone, text) => `https://wa.me/${BC.normalizePhone(phone)}?text=${encodeURIComponent(text)}`;

  /* ---------- Bookings ---------- */

  function renderBookings() {
    const term = $("search").value.trim().toLowerCase();
    const list = state.bookings
      .filter((b) => $("filter").value === "all" || isOpen(b))
      .filter((b) => !term || [b.ref, b.business, b.name, b.phone, b.receiverName, b.receiverPhone].some((v) => String(v || "").toLowerCase().includes(term)));
    const box = $("bookingList");
    if (!list.length) {
      box.replaceChildren(h("p", { class: "empty" }, state.bookings.length ? "Nothing matches." : "No bookings yet. Add the first one above."));
      return;
    }
    box.replaceChildren(...list.map((b) => {
      const loads = state.loads.filter((l) => l.dir === b.dir && (l.status !== "Delivered" || l.id === b.loadId));
      const update = `${brand} update\nRef: ${b.ref}\nStatus: ${b.status}\nTotal: ${BC.rs(b.total)}${b.paid ? " (paid)" : ""}`;
      return h("div", { class: "item" },
        h("div", { class: "item-head" },
          h("h3", {}, `${b.business ? b.business + " (" + (b.name || "no contact") + ")" : b.name || "No name"} · ${b.kg} kg`),
          h("span", { class: "num" }, h("b", {}, BC.rs(b.total)), BC.num(b.cod) ? ` + collect ${BC.rs(b.cod)}` : "")),
        h("div", { class: "small muted" }, `${b.ref} · ${BC.DIRECTIONS[b.dir].label} · ${b.goods || "goods not stated"}`),
        b.pickupAddress && h("div", { class: "small" }, `Pickup: ${b.pickupAddress}`),
        h("div", { class: "small" }, `To: ${[b.receiverName || "receiver not given", b.receiverPhone, b.deliveryAddress].filter(Boolean).join(" · ")}`,
          ` (${isDoor(b) ? "door delivery" : "collects from office"})`),
        h("div", { class: "controls" },
          select(BC.STATUSES.map((s) => [s, s]), b.status, (v) => { b.status = v; save(); }, "Status"),
          select([["", "No load yet"], ...loads.map((l) => [l.id, loadName(l)])], b.loadId || "", (v) => { b.loadId = v || null; save(); }, "Truck load"),
          h("label", { class: "check small" }, "Weighed kg ",
            h("input", { type: "number", min: "0", step: "any", value: b.kg, class: "mini",
              onchange: (e) => { b.kg = BC.num(e.target.value); b.total = price(b).total; save(); } })),
          h("label", { class: "check small" },
            h("input", { type: "checkbox", checked: !!b.paid, onchange: (e) => { b.paid = e.target.checked; save(); } }), "Freight paid"),
          BC.num(b.cod) > 0 && h("label", { class: "check small" },
            h("input", { type: "checkbox", checked: !!b.codRemitted, onchange: (e) => { b.codRemitted = e.target.checked; save(); } }), "Cash sent to sender")),
        h("div", { class: "actions", style: "margin-top:10px" },
          BC.normalizePhone(b.phone)
            ? h("a", { class: "btn", href: wa(b.phone, update), target: "_blank", rel: "noopener" }, "Send update on WhatsApp")
            : h("span", { class: "small muted" }, "No valid phone for updates"),
          BC.normalizePhone(b.receiverPhone) &&
            h("a", { class: "btn", href: wa(b.receiverPhone, update), target: "_blank", rel: "noopener" }, "Message receiver"),
          h("button", { type: "button", class: "danger", onclick: () => {
            if (confirm(`Delete booking ${b.ref}?`)) { state.bookings = state.bookings.filter((x) => x !== b); save(); }
          } }, "Delete")));
    }));
  }

  $("readPaste").addEventListener("click", () => {
    const p = BC.parseMessage($("paste").value);
    const note = $("pasteNote");
    if (!p) {
      note.textContent = "Could not find a booking ref in that text. Fill the form by hand instead.";
      return;
    }
    const f = $("bookingForm").elements;
    f.dir.value = p.dir;
    f.ref.value = p.ref;
    f.kg.value = p.kg || "";
    f.business.value = p.business;
    f.name.value = p.name;
    f.phone.value = p.phone;
    f.goods.value = p.goods;
    f.pickupAddress.value = p.pickupAddress;
    f.deliveryAddress.value = p.deliveryAddress;
    f.receiverName.value = p.receiverName;
    f.receiverPhone.value = p.receiverPhone;
    f.delivery.checked = p.delivery;
    f.cod.value = p.cod || "";
    note.textContent = p.handTyped
      ? `Read a hand-typed SMS as ${p.ref}. Check every field, and call the customer to confirm the price: none was quoted.`
      : `Read ${p.ref}. Customer was quoted ${BC.rs(p.quotedTotal)}. Check the details and save.`;
  });

  $("bookingForm").addEventListener("submit", (e) => {
    e.preventDefault();
    const d = Object.fromEntries(new FormData(e.target));
    const ref = d.ref.trim() || BC.makeRef(d.dir);
    if (state.bookings.some((b) => b.ref === ref)) {
      $("pasteNote").textContent = `${ref} is already saved.`;
      return;
    }
    const b = {
      ref, dir: d.dir, business: d.business.trim(), name: d.name.trim(), phone: d.phone.trim(), goods: d.goods.trim(), kg: BC.num(d.kg), cod: BC.num(d.cod),
      pickupAddress: d.pickupAddress.trim(), deliveryAddress: d.deliveryAddress.trim(), delivery: "delivery" in d,
      receiverName: d.receiverName.trim(), receiverPhone: d.receiverPhone.trim(),
      status: "Booked", loadId: null, paid: false, codRemitted: false, created: today(),
    };
    b.total = price(b).total;
    state.bookings.unshift(b);
    e.target.reset();
    $("paste").value = "";
    $("pasteNote").textContent = `Saved ${ref}.`;
    save();
  });

  $("filter").addEventListener("change", renderBookings);
  $("search").addEventListener("input", renderBookings);

  /* ---------- Loads ---------- */

  function manifest(l, bookings) {
    const lines = bookings.map((b, i) =>
      `${i + 1}. ${b.ref} · from ${b.business ? b.business + " / " : ""}${b.name} ${b.phone} · to ${b.receiverName || "?"} ${b.receiverPhone || ""} · ${b.goods} · ${b.kg} kg` +
      (isDoor(b) ? ` · deliver: ${b.deliveryAddress}` : " · receiver collects") +
      (BC.num(b.cod) ? ` · COLLECT ${BC.rs(b.cod)}` : "") +
      (b.paid ? "" : ` · freight due ${BC.rs(b.total)}`));
    const kg = bookings.reduce((s, b) => s + BC.num(b.kg), 0);
    return [`${brand} manifest: ${BC.DIRECTIONS[l.dir].label}`, `Departs ${l.date}${l.trucker ? " · " + l.trucker : ""}`, `${bookings.length} bookings · ${kg} kg`, "", ...lines].join("\n");
  }

  function renderLoads() {
    const box = $("loadList");
    if (!state.loads.length) {
      box.replaceChildren(h("p", { class: "empty" }, "No loads yet. Create one, then assign bookings to it from the Bookings tab."));
      return;
    }
    box.replaceChildren(...state.loads.map((l) => {
      const bookings = state.bookings.filter((b) => b.loadId === l.id);
      const p = BC.loadPnl(bookings, l, state.costs);
      const copied = h("span", { class: "small muted", role: "status" });
      return h("div", { class: "item" },
        h("div", { class: "item-head" }, h("h3", {}, loadName(l)), h("span", { class: "tag" }, l.status)),
        h("div", { class: "small muted" }, `${p.count} bookings · ${p.kg} kg`),
        h("div", { class: "pnl" },
          h("span", {}, `Sales ${BC.rs(p.revenue)}`),
          h("span", {}, `Trucker ${BC.rs(p.trucker)}`),
          h("span", {}, `Handling ${BC.rs(p.handling)}`),
          h("span", {}, `Loss allowance ${BC.rs(p.lossAllowance)}`),
          h("b", { class: p.profit >= 0 ? "pos" : "neg" }, `Kept ${BC.rs(p.profit)} (${Math.round(p.marginPct * 100)}%)`)),
        h("div", { class: "controls" },
          select(BC.STATUSES.slice(2).map((s) => [s, `Mark all: ${s}`]), BC.STATUSES.includes(l.status) ? l.status : "Loaded", (v) => {
            l.status = v;
            bookings.forEach((b) => { b.status = v; });
            save();
          }, "Set status for the load and its bookings"),
          h("label", { class: "check small" }, "Rs/kg paid ",
            h("input", { type: "number", min: "0", step: "any", value: l.ratePerKg, class: "mini",
              onchange: (e) => { l.ratePerKg = BC.num(e.target.value); save(); } }))),
        h("div", { class: "actions", style: "margin-top:10px" },
          h("button", { type: "button", onclick: async () => {
            try { await navigator.clipboard.writeText(manifest(l, bookings)); copied.textContent = "Manifest copied."; }
            catch { copied.textContent = "Copy failed. Select the text from a WhatsApp draft instead."; }
          } }, "Copy manifest"),
          h("a", { class: "btn", href: `https://wa.me/?text=${encodeURIComponent(manifest(l, bookings))}`, target: "_blank", rel: "noopener" }, "Send manifest on WhatsApp"),
          h("button", { type: "button", class: "danger", onclick: () => {
            if (!confirm(`Delete this load? Its ${p.count} bookings are kept and become unassigned.`)) return;
            bookings.forEach((b) => { b.loadId = null; });
            state.loads = state.loads.filter((x) => x !== l);
            save();
          } }, "Delete"),
          copied));
    }));
  }

  const loadForm = $("loadForm");
  const fillRate = () => { loadForm.elements.ratePerKg.value = state.costs.buy[loadForm.elements.dir.value]; };
  loadForm.elements.dir.addEventListener("change", fillRate);
  loadForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const d = Object.fromEntries(new FormData(e.target));
    state.loads.unshift({ id: "L" + Date.now().toString(36), dir: d.dir, date: d.date, trucker: d.trucker.trim(), ratePerKg: BC.num(d.ratePerKg), status: "Loading" });
    e.target.reset();
    resetLoadForm();
    save();
  });
  function resetLoadForm() {
    loadForm.elements.date.value = today();
    fillRate();
  }

  /* ---------- Money ---------- */

  function renderMoney() {
    const month = $("month").value || today().slice(0, 7);
    const s = BC.monthSummary(state.loads, state.bookings, state.costs, month);
    const stat = (label, value, cls) => h("div", { class: "stat" }, h("span", { class: "small muted" }, label), h("b", { class: cls || "" }, value));
    $("moneyStats").replaceChildren(
      stat("Truck loads", String(s.loads)),
      stat("Kg moved", s.kg.toLocaleString("en-PK")),
      stat("Sales", BC.rs(s.revenue)),
      stat("Kept after truck and handling", BC.rs(s.contribution)),
      stat("Fixed costs", BC.rs(s.fixed)),
      stat("Net for the month", BC.rs(s.net), s.net >= 0 ? "pos" : "neg"));
    const unpaid = state.bookings.filter((b) => !b.paid).reduce((t, b) => t + BC.num(b.total), 0);
    const codHeld = state.bookings.filter((b) => b.status === "Delivered" && !b.codRemitted).reduce((t, b) => t + BC.num(b.cod), 0);
    $("moneyNote").replaceChildren(
      h("p", {}, s.breakEvenKg
        ? `You keep ${BC.rs(s.perKg)} per kg this month. Break-even is ${s.breakEvenKg.toLocaleString("en-PK")} kg a month, about ${Math.ceil(s.breakEvenKg / 4.33).toLocaleString("en-PK")} kg a week.`
        : "Break-even shows here once a load in this month has bookings and makes money per kg."),
      h("p", {}, `Freight not yet paid by customers: ${BC.rs(unpaid)}.`),
      h("p", { style: "margin:0" }, `Cash collected for senders and not yet sent to them: ${BC.rs(codHeld)}.`));

    const rows = BC.customerSummary(state.bookings, month);
    $("customerTable").replaceChildren(rows.length
      ? h("table", { class: "cust" },
          h("thead", {}, h("tr", {}, ["Customer", "Bookings", "Kg", "Sales", "Unpaid", "Cash to send"].map((c) => h("th", {}, c)))),
          h("tbody", {}, rows.map((r) => h("tr", {},
            h("td", {}, r.isBusiness ? h("b", {}, r.label) : r.label, r.phone ? h("div", { class: "small muted" }, r.phone) : null),
            h("td", {}, String(r.bookings)),
            h("td", {}, r.kg.toLocaleString("en-PK")),
            h("td", {}, BC.rs(r.sales)),
            h("td", { class: r.unpaid ? "neg" : "" }, BC.rs(r.unpaid)),
            h("td", {}, BC.rs(r.codHeld))))))
      : h("p", { class: "empty" }, "No bookings created this month."));
  }
  $("month").addEventListener("change", renderMoney);

  /* ---------- Settings ---------- */

  const costForm = $("costForm");
  function fillCosts() {
    const c = state.costs, f = costForm.elements;
    f.up.value = c.buy.up;
    f.down.value = c.buy.down;
    f.handlingPerKg.value = c.handlingPerKg;
    f.lossPct.value = +(c.lossPct * 100).toFixed(2);
    f.fixedMonthly.value = c.fixedMonthly;
  }
  costForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const d = Object.fromEntries(new FormData(e.target));
    state.costs = { buy: { up: BC.num(d.up), down: BC.num(d.down) }, handlingPerKg: BC.num(d.handlingPerKg), lossPct: BC.num(d.lossPct) / 100, fixedMonthly: BC.num(d.fixedMonthly) };
    save();
    fillRate();
    $("costNote").textContent = saveFailed ? "" : " Saved.";
  });

  function download(name, text, type) {
    const a = h("a", { href: URL.createObjectURL(new Blob([text], { type })), download: name });
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }
  $("exportJson").addEventListener("click", () => download(`baltistan-cargo-${today()}.json`, JSON.stringify(state, null, 2), "application/json"));
  $("exportCsv").addEventListener("click", () => {
    const cols = ["ref", "created", "dir", "business", "name", "phone", "receiverName", "receiverPhone", "goods", "kg", "total", "cod", "status", "paid", "codRemitted", "loadId", "pickupAddress", "delivery", "deliveryAddress"];
    // Quote every cell, and neutralise cells a spreadsheet would run as a formula.
    const cell = (v) => {
      let s = String(v ?? "");
      if (/^[=+\-@\t\r]/.test(s)) s = "'" + s;
      return `"${s.replace(/"/g, '""')}"`;
    };
    download(`bookings-${today()}.csv`, [cols.join(","), ...state.bookings.map((b) => cols.map((c) => cell(b[c])).join(","))].join("\n"), "text/csv");
  });
  $("importJson").addEventListener("change", async (e) => {
    const file = e.target.files[0];
    e.target.value = "";
    if (!file) return;
    let data;
    try {
      data = JSON.parse(await file.text());
    } catch {
      alert("That file is not a valid backup.");
      return;
    }
    if (!Array.isArray(data?.bookings) || !Array.isArray(data?.loads)) {
      alert("That file is not a Baltistan Cargo backup.");
      return;
    }
    if (!confirm(`Replace everything on this device with the backup (${data.bookings.length} bookings, ${data.loads.length} loads)?`)) return;
    state = clean(data);
    fillCosts();
    save();
  });

  /* ---------- Shell ---------- */

  document.querySelectorAll(".tabs button").forEach((btn) => btn.addEventListener("click", () => {
    document.querySelectorAll(".tabs button").forEach((b) => b.setAttribute("aria-selected", String(b === btn)));
    for (const name of ["bookings", "loads", "money", "settings"]) $("tab-" + name).hidden = name !== btn.dataset.tab;
  }));

  const warning = h("div", { class: "card notice small", role: "alert", hidden: true },
    "This browser is not saving your data (private window or storage blocked). Export a backup before closing the page.");
  document.querySelector("main").prepend(warning);

  function render() {
    warning.hidden = !saveFailed;
    renderBookings();
    renderLoads();
    renderMoney();
  }

  // After one online login the board also opens offline, so a handler can keep working through a shutdown.
  if ("serviceWorker" in navigator) addEventListener("load", () => navigator.serviceWorker.register("sw.js").catch(() => {}));
  const offlineNote = h("div", { class: "card notice small", role: "status", hidden: true },
    "Offline. The board still works and saves on this device. Paste SMS bookings as usual; WhatsApp buttons will work once you are back online.");
  document.querySelector("main").prepend(offlineNote);
  const showConnection = () => { offlineNote.hidden = navigator.onLine !== false; };
  addEventListener("online", showConnection);
  addEventListener("offline", showConnection);
  showConnection();

  $("month").value = today().slice(0, 7);
  resetLoadForm();
  fillCosts();
  render();
})();
