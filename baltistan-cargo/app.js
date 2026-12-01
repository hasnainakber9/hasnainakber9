(function () {
  const { rates, whatsappNumber, brand } = window.BC_CONFIG;
  const I = window.BC_I18N;
  const LANG_KEY = "bc-lang";
  const form = document.getElementById("booking");
  const $ = (id) => document.getElementById(id);

  let saved = null;
  try { saved = localStorage.getItem(LANG_KEY); } catch {}
  let lang = I.pickLang(location.search, saved, navigator.language);

  const t = (key, vars) => I.t(lang, key, vars);
  const money = (n) => I.money(lang, n);

  function applyLang() {
    const html = document.documentElement;
    html.lang = lang;
    html.dir = lang === "ur" ? "rtl" : "ltr";
    document.title = t("pageTitle");
    document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
    document.querySelectorAll("[data-i18n-ph]").forEach((el) => { el.placeholder = t(el.dataset.i18nPh); });
    document.querySelectorAll("[data-i18n-aria]").forEach((el) => { el.setAttribute("aria-label", t(el.dataset.i18nAria)); });
    $("pickupText").textContent = t("pickup", { fee: money(rates.doorPickup) });
    $("deliveryText").textContent = t("delivery", { fee: money(rates.doorDelivery) });
    $("codNote").textContent = t("codNote", { pct: rates.codPct * 100, min: money(rates.codMin) });
    const toggle = $("langToggle");
    toggle.textContent = t("switchTo");
    toggle.lang = lang === "ur" ? "en" : "ur";
    toggle.setAttribute("aria-label", t("switchLabel"));
    $("addrLink").href = `address?lang=${lang}`;
    $("bizRate").href = `https://wa.me/${whatsappNumber || ""}?text=${encodeURIComponent(t("bizRateMsg"))}`;
    $("error").hidden = true;
    render();
  }

  $("langToggle").addEventListener("click", () => {
    lang = lang === "ur" ? "en" : "ur";
    try { localStorage.setItem(LANG_KEY, lang); } catch {}
    applyLang();
  });

  function read() {
    const d = new FormData(form);
    return {
      dir: d.get("dir"),
      kg: d.get("kg"),
      goods: String(d.get("goods") || "").trim(),
      pickup: d.has("pickup"),
      pickupAddress: String(d.get("pickupAddress") || "").trim(),
      delivery: d.has("delivery"),
      deliveryAddress: String(d.get("deliveryAddress") || "").trim(),
      cod: d.get("cod"),
      business: String(d.get("business") || "").trim(),
      name: String(d.get("name") || "").trim(),
      phone: String(d.get("phone") || "").trim(),
      receiverName: String(d.get("receiverName") || "").trim(),
      receiverPhone: String(d.get("receiverPhone") || "").trim(),
    };
  }

  function render() {
    const input = read();
    $("pickupAddressField").hidden = !input.pickup;
    $("deliveryAddressLabel").textContent = t(input.delivery ? "receiverAddressReq" : "receiverAddressOpt");
    $("deliveryAddressNote").textContent = input.delivery ? "" : t("receiverCollects");
    const q = BC.quote(input, rates);
    const dl = $("quote");
    dl.replaceChildren();
    const line = (label, value, cls) => {
      const dt = document.createElement("dt");
      const dd = document.createElement("dd");
      dt.textContent = label;
      dd.textContent = value;
      if (cls) dt.className = dd.className = cls;
      dl.append(dt, dd);
    };
    if (!q.kg) {
      line(t("enterWeight"), "");
      return q;
    }
    const atMin = q.freight === rates.minCharge && q.kg * rates.perKg[input.dir] < rates.minCharge;
    line(atMin ? t("freightMin") : t("freight", { kg: q.kg, rate: money(rates.perKg[input.dir]) }), money(q.freight));
    if (q.pickup) line(t("pickupLine"), money(q.pickup));
    if (q.delivery) line(t("deliveryLine"), money(q.delivery));
    if (q.codFee) line(t("codLine", { cod: money(q.cod) }), money(q.codFee));
    line(t("total"), money(q.total), "total");
    return q;
  }

  function validate(input, q) {
    if (!q.kg) return ["errKg", "kg"];
    if (!input.goods) return ["errGoods", "goods"];
    if (input.pickup && !input.pickupAddress) return ["errPickup", "pickupAddress"];
    if (!input.name) return ["errName", "name"];
    if (!BC.normalizePhone(input.phone)) return ["errPhone", "phone"];
    if (!input.receiverName) return ["errReceiverName", "receiverName"];
    if (!BC.normalizePhone(input.receiverPhone)) return ["errReceiverPhone", "receiverPhone"];
    if (input.delivery && !input.deliveryAddress) return ["errDelivery", "deliveryAddress"];
    return null;
  }

  form.addEventListener("input", () => {
    $("error").hidden = true;
    render();
  });

  // Returns the booking ready to send, or null after showing what is missing.
  function readBooking() {
    const input = read();
    const q = render();
    const problem = validate(input, q);
    if (problem) {
      $("error").textContent = t(problem[0]);
      $("error").hidden = false;
      $(problem[1]).focus();
      return null;
    }
    return { ...input, kg: q.kg, cod: q.cod, total: q.total, brand, ref: BC.makeRef(input.dir) };
  }

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const b = readBooking();
    if (!b) return;
    // The message stays in English so the operator board can parse it, whatever language the page is in.
    window.open(`https://wa.me/${whatsappNumber || ""}?text=${encodeURIComponent(BC.buildMessage(b))}`, "_blank", "noopener");
  });

  $("bookSms").addEventListener("click", () => {
    const b = readBooking();
    if (b) location.href = BC.smsLink(whatsappNumber, BC.buildSms(b));
  });

  // Offline: say so, and put SMS booking first.
  function showConnection() {
    const offline = navigator.onLine === false;
    $("offlineBanner").hidden = !offline;
    $("bookButtons").classList.toggle("offline", offline);
  }
  addEventListener("online", showConnection);
  addEventListener("offline", showConnection);
  showConnection();

  // Keep the page, prices and calculator working with no connection after the first visit.
  if ("serviceWorker" in navigator) addEventListener("load", () => navigator.serviceWorker.register("sw.js").catch(() => {}));

  applyLang();
})();
