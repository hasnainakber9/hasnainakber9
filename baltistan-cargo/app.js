(function () {
  const { rates, whatsappNumber, brand } = window.BC_CONFIG;
  const I = window.BC_I18N;
  const LANG_KEY = "bc-lang";
  const DRAFT_KEY = "bc-draft";
  const form = document.getElementById("booking");
  const $ = (id) => document.getElementById(id);
  const store = {
    get(k) { try { return localStorage.getItem(k); } catch { return null; } },
    set(k, v) { try { localStorage.setItem(k, v); } catch {} },
  };

  let lang = I.pickLang(location.search, store.get(LANG_KEY), navigator.language);
  let step = 1;
  let ref = BC.makeRef("up"); // one ref per booking, so sending twice is still one booking
  let sentBy = "wa";
  const t = (key, vars) => I.t(lang, key, vars);
  const money = (n) => I.money(lang, n);
  const ltr = (s) => `\u2066${s}\u2069`; // keeps phone and booking numbers in order inside Urdu text

  function read() {
    const d = new FormData(form);
    const text = (k) => String(d.get(k) || "").trim();
    const delivery = !!d.get("delivery");
    const pickup = !!d.get("pickup");
    return {
      dir: d.get("dir"), kg: d.get("kg"), cod: d.get("cod"), goods: text("goods"),
      pickup, pickupAddress: pickup ? text("pickupAddress") : "",
      delivery, deliveryAddress: delivery ? text("deliveryAddress") : "",
      business: text("business"), name: text("name"), phone: text("phone"),
      receiverName: text("receiverName"), receiverPhone: text("receiverPhone"),
    };
  }

  /* ---------- Draft: a half-filled booking survives a closed tab ---------- */

  const SENDER = ["name", "phone", "business"];
  function saveDraft(sent = false) {
    store.set(DRAFT_KEY, JSON.stringify({ ref, sent, fields: Object.fromEntries(new FormData(form)) }));
  }
  function loadDraft() {
    let d;
    try { d = JSON.parse(store.get(DRAFT_KEY)); } catch {}
    if (!d || !d.fields || typeof d.ref !== "string") return;
    // Already sent: the next visit is a new booking with a new number, so keep only the sender.
    if (!d.sent) ref = d.ref;
    for (const [k, v] of Object.entries(d.fields)) {
      if (d.sent && !SENDER.includes(k)) continue;
      const el = form.elements[k];
      if (el) el.value = v;
    }
  }

  /* ---------- Drawing ---------- */

  const row = (label, value, cls) => {
    const div = document.createElement("div");
    const dt = document.createElement("dt");
    const dd = document.createElement("dd");
    dt.textContent = label;
    dd.textContent = value;
    if (cls) div.className = cls;
    div.append(dt, dd);
    return div;
  };

  function render() {
    const b = read();
    const q = BC.quote(b, rates);
    ref = ref.replace(/^BC-[UD]-/, b.dir === "down" ? "BC-D-" : "BC-U-");
    $("pickupAddressField").hidden = !b.pickup;
    $("deliveryAddressField").hidden = !b.delivery;
    document.querySelectorAll("#chips button").forEach((c) => c.setAttribute("aria-pressed", String(BC.num(b.kg) === Number(c.dataset.kg))));

    const rate = rates.perKg[b.dir];
    const atMin = q.kg > 0 && q.kg * rate < rates.minCharge;
    $("price").textContent = q.kg ? money(q.total) : "–";
    $("priceNote").textContent = !q.kg ? t("enterWeight") : atMin ? t("minNote", { min: money(rates.minCharge) }) : t("rateNote", { rate: money(rate) });

    $("slipRef").textContent = ref;
    const who = (name, phone) => [name, phone && ltr(phone)].filter(Boolean).join(" · ");
    $("slipRows").replaceChildren(
      row(t("slipRoute"), t(b.dir)),
      row(t("slipGoods"), b.goods),
      row(t("slipWeight"), q.kg ? t("kgValue", { kg: q.kg }) : ""),
      row(t("slipFrom"), who(b.business || b.name, b.phone)),
      row(t("slipTo"), who(b.receiverName, b.receiverPhone)),
      ...(b.pickupAddress ? [row(t("slipPickup"), b.pickupAddress)] : []),
      ...(b.deliveryAddress ? [row(t("slipDrop"), b.deliveryAddress)] : []));
    const lines = [row(t("freight"), money(q.freight))];
    if (q.pickup) lines.push(row(t("pickupLine"), money(q.pickup)));
    if (q.delivery) lines.push(row(t("deliveryLine"), money(q.delivery)));
    if (q.codFee) lines.push(row(t("codLine", { cod: money(q.cod) }), money(q.codFee)));
    lines.push(row(t("total"), money(q.total), "sum"));
    $("slipMoney").replaceChildren(...lines);
    return { ...b, kg: q.kg, cod: q.cod, total: q.total, brand, ref };
  }

  function drawStep() {
    $("stage").dataset.step = step;
    document.querySelectorAll("[data-panel]").forEach((p) => { p.hidden = Number(p.dataset.panel) !== step; });
    document.querySelectorAll("#progress li").forEach((li, i) => li.classList.toggle("on", i < step));
    $("progress").hidden = step === 5;
    $("bar").hidden = step === 5;
    $("back").hidden = step === 1;
    $("next").hidden = step === 4;
    $("next").textContent = t(step === 1 ? "bookThis" : "next");
    // On a phone the slip has no column of its own, so it moves into the check step.
    const narrow = matchMedia("(max-width: 860px)").matches;
    (narrow && step === 4 ? $("slipHere") : $("slipCol")).append($("slip"));
    if (step === 5) $("sentText").textContent = t(sentBy === "sms" ? "sentSms" : "sentWa", { ref: ltr(ref) });
  }

  function go(to, push = true) {
    step = to;
    if (push) history.pushState({ step }, "");
    drawStep();
    const legend = document.querySelector(`[data-panel="${step}"] legend`);
    legend.focus({ preventScroll: true });
    if (form.getBoundingClientRect().top < 0 || step > 1) $("stage").scrollIntoView({ block: "start", behavior: "instant" });
  }

  function applyLang() {
    const html = document.documentElement;
    html.lang = lang;
    html.dir = lang === "ur" ? "rtl" : "ltr";
    document.title = t("pageTitle");
    document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
    document.querySelectorAll("[data-i18n-ph]").forEach((el) => { el.placeholder = t(el.dataset.i18nPh); });
    document.querySelectorAll("[data-i18n-aria]").forEach((el) => { el.setAttribute("aria-label", t(el.dataset.i18nAria)); });
    $("pickupFee").textContent = "+ " + money(rates.doorPickup);
    $("deliveryFee").textContent = "+ " + money(rates.doorDelivery);
    const codVars = { pct: rates.codPct * 100, min: money(rates.codMin) };
    $("codNote").textContent = t("codNote", codVars);
    $("cashText").textContent = t("cashText", codVars);
    document.querySelectorAll("[data-addr]").forEach((a) => { a.href = `address?lang=${lang}`; });
    $("bizRate").href = `https://wa.me/${whatsappNumber}?text=${encodeURIComponent(t("bizRateMsg"))}`;
    $("footNum").textContent = BC.localPhone(whatsappNumber);
    $("footNum").href = `tel:+${whatsappNumber}`;
    const toggle = $("langToggle");
    toggle.textContent = t("switchTo");
    toggle.lang = lang === "ur" ? "en" : "ur";
    toggle.setAttribute("aria-label", t("switchLabel"));
    clearErrors();
    render();
    drawStep();
  }

  /* ---------- Checking ---------- */

  function clearErrors() {
    form.querySelectorAll(".err").forEach((e) => e.remove());
    form.querySelectorAll("[aria-invalid]").forEach((e) => { e.removeAttribute("aria-invalid"); e.removeAttribute("aria-describedby"); });
  }

  function problems(n, b) {
    if (n === 1) return [!BC.num(b.kg) && ["kg", "errKg"], !b.goods && ["goods", "errGoods"]].filter(Boolean);
    if (n === 2) return [b.pickup && !b.pickupAddress && ["pickupAddress", "errPickup"], b.delivery && !b.deliveryAddress && ["deliveryAddress", "errDelivery"]].filter(Boolean);
    if (n === 3) return [
      !b.name && ["name", "errName"], !BC.normalizePhone(b.phone) && ["phone", "errPhone"],
      !b.receiverName && ["receiverName", "errReceiverName"], !BC.normalizePhone(b.receiverPhone) && ["receiverPhone", "errPhone"],
    ].filter(Boolean);
    return [];
  }

  function check(n) {
    clearErrors();
    const bad = problems(n, read());
    for (const [id, key] of bad) {
      const p = document.createElement("p");
      p.className = "err";
      p.id = id + "-err";
      p.textContent = t(key);
      $(id).setAttribute("aria-invalid", "true");
      $(id).setAttribute("aria-describedby", p.id);
      $(id).closest(".field").append(p);
    }
    if (bad.length) $(bad[0][0]).focus();
    return !bad.length;
  }

  /* ---------- Sending ---------- */

  function send(by) {
    // Someone can reach the last step from a saved link or the forward button, so check everything again.
    for (const n of [1, 2, 3]) {
      if (problems(n, read()).length) { go(n); check(n); return; }
    }
    const b = render();
    sentBy = by;
    // The message stays in English so the operator board can read it back.
    if (by === "sms") location.href = BC.smsLink(whatsappNumber, BC.buildSms(b));
    else window.open(`https://wa.me/${whatsappNumber}?text=${encodeURIComponent(BC.buildMessage(b))}`, "_blank", "noopener");
    saveDraft(true);
    if (step !== 5) go(5);
  }

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    if (step < 4 && check(step)) go(step + 1);
  });
  form.addEventListener("input", (e) => {
    const id = e.target.id;
    if (id && $(id + "-err")) { $(id + "-err").remove(); e.target.removeAttribute("aria-invalid"); }
    render();
    saveDraft();
  });
  $("chips").addEventListener("click", (e) => {
    if (!e.target.dataset.kg) return;
    $("kg").value = e.target.dataset.kg;
    $("kg").dispatchEvent(new Event("input", { bubbles: true }));
  });
  $("back").addEventListener("click", () => go(step - 1));
  $("bookWa").addEventListener("click", () => send("wa"));
  $("bookSms").addEventListener("click", () => send("sms"));
  $("resend").addEventListener("click", () => send(sentBy));
  $("another").addEventListener("click", () => {
    // Keep the sender's own details; everything else starts fresh.
    const b = read();
    form.reset();
    for (const k of SENDER) form.elements[k].value = b[k];
    ref = BC.makeRef("up");
    saveDraft();
    render();
    go(1);
  });
  $("langToggle").addEventListener("click", () => {
    lang = lang === "ur" ? "en" : "ur";
    store.set(LANG_KEY, lang);
    applyLang();
  });
  addEventListener("popstate", (e) => go((e.state && e.state.step) || 1, false));
  matchMedia("(max-width: 860px)").addEventListener("change", drawStep);

  // Offline: say so, and put SMS booking first.
  function showConnection() {
    const offline = navigator.onLine === false;
    $("offlineBanner").hidden = !offline;
    $("send").classList.toggle("offline", offline);
  }
  addEventListener("online", showConnection);
  addEventListener("offline", showConnection);

  loadDraft();
  applyLang();
  showConnection();
  history.replaceState({ step: 1 }, "");

  // Keep the page, prices and booking working with no connection after the first visit.
  if ("serviceWorker" in navigator) addEventListener("load", () => navigator.serviceWorker.register("sw.js").catch(() => {}));
})();
