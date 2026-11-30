// Shared logic for the customer page and the operator board. No DOM in here so it can be tested in Node.
(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.BC = api;
})(typeof self !== "undefined" ? self : this, function () {
  const DIRECTIONS = {
    up: { label: "Rawalpindi → Skardu", from: "Rawalpindi", to: "Skardu" },
    down: { label: "Skardu → Rawalpindi", from: "Skardu", to: "Rawalpindi" },
  };
  const STATUSES = ["Booked", "Collected", "Loaded", "In transit", "Arrived", "Delivered"];

  const num = (v) => {
    const n = Number(String(v ?? "").replace(/,/g, ""));
    return Number.isFinite(n) && n > 0 ? n : 0;
  };

  function quote(input, rates) {
    const kg = num(input.kg);
    const cod = num(input.cod);
    const freight = kg ? Math.max(Math.round(kg * rates.perKg[input.dir]), rates.minCharge) : 0;
    const pickup = kg && input.pickup ? rates.doorPickup : 0;
    const delivery = kg && input.delivery ? rates.doorDelivery : 0;
    const codFee = kg && cod ? Math.max(Math.round(cod * rates.codPct), rates.codMin) : 0;
    return { kg, cod, freight, pickup, delivery, codFee, total: freight + pickup + delivery + codFee };
  }

  // Pakistani numbers in any common form -> "92XXXXXXXXXX" for wa.me links. Returns "" if unusable.
  function normalizePhone(raw) {
    let d = String(raw ?? "").replace(/\D/g, "");
    if (d.startsWith("0092")) d = d.slice(2);
    else if (d.startsWith("0")) d = "92" + d.slice(1);
    else if (d.length === 10 && d.startsWith("3")) d = "92" + d;
    return d.length >= 11 && d.length <= 13 ? d : "";
  }

  function makeRef(dir, date = new Date(), rand = Math.random) {
    const p = (n) => String(n).padStart(2, "0");
    const stamp = String(date.getFullYear()).slice(2) + p(date.getMonth() + 1) + p(date.getDate());
    const abc = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
    let tail = "";
    for (let i = 0; i < 4; i++) tail += abc[Math.floor(rand() * abc.length)];
    return `BC-${dir === "down" ? "D" : "U"}-${stamp}-${tail}`;
  }

  const yesNo = (on, address) => (on ? `Yes${address ? " — " + address : ""}` : "No");

  // The WhatsApp message is the booking record: readable by a person, parseable by the operator board.
  function buildMessage(b) {
    return [
      `*${b.brand || "Baltistan Cargo"} booking*`,
      `Ref: ${b.ref}`,
      `Route: ${DIRECTIONS[b.dir].label}`,
      `Business: ${b.business || ""}`,
      `Name: ${b.name}`,
      `Phone: ${b.phone}`,
      `Receiver: ${b.receiverName || ""}`,
      `Receiver phone: ${b.receiverPhone || ""}`,
      `Receiver address: ${b.deliveryAddress || ""}`,
      `Goods: ${b.goods}`,
      `Weight (kg): ${b.kg}`,
      `Door pickup: ${yesNo(b.pickup, b.pickupAddress)}`,
      `Door delivery: ${b.delivery ? "Yes" : "No"}`,
      `Cash to collect (Rs): ${b.cod || 0}`,
      `Quoted total (Rs): ${b.total}`,
    ].join("\n");
  }

  // Compact one-line booking for SMS, which still gets through when mobile data is cut.
  // Order matters: the board reads fields by position.
  const SMS_FIELDS = ["ref", "dir", "kg", "total", "cod", "name", "phone", "business", "goods",
    "receiverName", "receiverPhone", "delivery", "deliveryAddress", "pickup", "pickupAddress"];
  const clean = (v) => String(v ?? "").replace(/[|\r\n]+/g, " ").replace(/\s+/g, " ").trim();

  function buildSms(b) {
    const v = { ...b, dir: b.dir === "down" ? "D" : "U", delivery: b.delivery ? 1 : 0, pickup: b.pickup ? 1 : 0, cod: b.cod || 0 };
    return "BC1|" + SMS_FIELDS.map((k) => clean(v[k])).join("|");
  }

  function parseSms(text) {
    const m = String(text ?? "").match(/BC1\|[^\r\n]*/);
    if (!m) return null;
    const parts = m[0].split("|").slice(1);
    const v = Object.fromEntries(SMS_FIELDS.map((k, i) => [k, (parts[i] ?? "").trim()]));
    if (!v.ref) return null;
    return {
      ref: v.ref, dir: v.dir === "D" ? "down" : "up", business: v.business, name: v.name, phone: v.phone, goods: v.goods,
      kg: num(v.kg), pickup: v.pickup === "1", pickupAddress: v.pickupAddress, delivery: v.delivery === "1",
      deliveryAddress: v.deliveryAddress, receiverName: v.receiverName, receiverPhone: v.receiverPhone,
      cod: num(v.cod), quotedTotal: num(v.total), viaSms: true,
    };
  }

  // Hand-typed SMS from the printed card, for people who never opened the site:
  //   BC Skardu 50kg apricots / Ali 03001234567 / to Sana 03127654321
  // Best effort only: the board marks it for checking and no price was quoted.
  const PHONE = /(?:\+?92|0)3\d{2}[\s-]?\d{7}/;
  function splitPerson(seg) {
    const m = String(seg || "").match(PHONE);
    const phone = m ? m[0].replace(/[\s-]/g, "") : "";
    const name = String(seg || "").replace(PHONE, " ")
      .replace(/^\s*(to|ko|for|وصول\s*کنندہ|بنام|کو)\s*[:\-]?\s*/i, "")
      .replace(/\s+/g, " ").trim();
    return { name, phone };
  }
  function parseLooseSms(text) {
    const m = String(text ?? "").match(/(?:^|\s)BC\s+(?!1\|)([^\r\n]+)/i);
    if (!m) return null;
    const [what = "", from = "", to = ""] = m[1].split("/");
    const kgMatch = what.match(/(\d+(?:\.\d+)?)\s*(?:kgs?|kilos?|کلو)/i);
    if (!kgMatch) return null;
    const down = /skardu|skd|سکردو/i.test(what);
    const goods = what.replace(kgMatch[0], " ")
      .replace(/rawalpindi|pindi|islamabad|isb|skardu|skd|راولپنڈی|پنڈی|اسلام\s*آباد|سکردو/gi, " ")
      .replace(/\s+/g, " ").trim();
    const sender = splitPerson(from);
    const receiver = splitPerson(to);
    return {
      ref: makeRef(down ? "down" : "up"), dir: down ? "down" : "up", business: "", name: sender.name, phone: sender.phone,
      goods, kg: num(kgMatch[1]), pickup: false, pickupAddress: "", delivery: false, deliveryAddress: "",
      receiverName: receiver.name, receiverPhone: receiver.phone, cod: 0, quotedTotal: 0, viaSms: true, handTyped: true,
    };
  }

  // "?&body=" is the form both Android and iPhone message apps accept.
  const smsLink = (number, body) => `sms:${number ? "+" + number : ""}?&body=${encodeURIComponent(body)}`;

  function parseMessage(text) {
    const sms = parseSms(text);
    if (sms) return sms;
    if (!/^[^\w\n]*Ref\s*:/im.test(String(text ?? ""))) return parseLooseSms(text);
    const field = (label) => {
      const safe = label.replace(/[()]/g, "\\$&");
      const m = String(text ?? "").match(new RegExp(`^[^\\w\\n]*${safe}[ \\t]*:[ \\t]*(.*)$`, "im"));
      return m ? m[1].replace(/\*/g, "").trim() : "";
    };
    const ref = field("Ref");
    if (!ref) return null;
    const door = (label) => {
      const v = field(label);
      const on = /^yes/i.test(v);
      return { on, address: on ? v.replace(/^yes\s*[—–-]?\s*/i, "") : "" };
    };
    const pickup = door("Door pickup");
    const delivery = door("Door delivery");
    return {
      ref,
      dir: /^skardu/i.test(field("Route")) || /^BC-D-/i.test(ref) ? "down" : "up",
      business: field("Business"),
      name: field("Name"),
      phone: field("Phone"),
      goods: field("Goods"),
      kg: num(field("Weight (kg)")),
      pickup: pickup.on,
      pickupAddress: pickup.address,
      delivery: delivery.on,
      // Older messages put the address after "Door delivery: Yes —".
      deliveryAddress: field("Receiver address") || delivery.address,
      receiverName: field("Receiver"),
      receiverPhone: field("Receiver phone"),
      cod: num(field("Cash to collect (Rs)")),
      quotedTotal: num(field("Quoted total (Rs)")),
    };
  }

  // Profit for one truck load. Cash collected for senders passes through and is not revenue.
  function loadPnl(bookings, load, costs) {
    const kg = bookings.reduce((s, b) => s + num(b.kg), 0);
    const revenue = bookings.reduce((s, b) => s + num(b.total), 0);
    const trucker = Math.round(kg * num(load.ratePerKg));
    const handling = Math.round(kg * num(costs.handlingPerKg));
    const lossAllowance = Math.round(revenue * num(costs.lossPct));
    const profit = revenue - trucker - handling - lossAllowance;
    return { kg, count: bookings.length, revenue, trucker, handling, lossAllowance, profit, marginPct: revenue ? profit / revenue : 0 };
  }

  function monthSummary(loads, bookings, costs, month) {
    const inMonth = loads.filter((l) => String(l.date || "").startsWith(month));
    const t = { loads: inMonth.length, kg: 0, revenue: 0, contribution: 0 };
    for (const l of inMonth) {
      const p = loadPnl(bookings.filter((b) => b.loadId === l.id), l, costs);
      t.kg += p.kg;
      t.revenue += p.revenue;
      t.contribution += p.profit;
    }
    t.fixed = num(costs.fixedMonthly);
    t.net = t.contribution - t.fixed;
    t.perKg = t.kg ? t.contribution / t.kg : 0;
    t.breakEvenKg = t.perKg > 0 ? Math.ceil(t.fixed / t.perKg) : null;
    return t;
  }

  // One row per customer for the month the bookings were created in. A business name groups its bookings
  // even when different staff send them; otherwise the person's name and phone do.
  function customerSummary(bookings, month) {
    const rows = new Map();
    for (const b of bookings) {
      if (!String(b.created || "").startsWith(month)) continue;
      const label = String(b.business || b.name || "No name").trim();
      const key = b.business ? "b:" + label.toLowerCase() : "p:" + label.toLowerCase() + "|" + normalizePhone(b.phone);
      const r = rows.get(key) || { label, phone: b.phone || "", isBusiness: !!b.business, bookings: 0, kg: 0, sales: 0, unpaid: 0, codHeld: 0 };
      r.bookings += 1;
      r.kg += num(b.kg);
      r.sales += num(b.total);
      if (!b.paid) r.unpaid += num(b.total);
      if (b.status === "Delivered" && !b.codRemitted) r.codHeld += num(b.cod);
      rows.set(key, r);
    }
    return [...rows.values()].sort((a, b) => b.kg - a.kg || b.sales - a.sales);
  }

  /* ---------- Rawalpindi hub address for Skardu shops ---------- */

  // A shop's code is its own mobile number, so codes need no central list and never clash.
  function hubCode(phone) {
    const d = normalizePhone(phone);
    if (!/^923\d{9}$/.test(d)) return "";
    return `BC-${d.slice(2, 5)}-${d.slice(5)}`;
  }

  const localPhone = (phone) => {
    const d = normalizePhone(phone);
    return /^92\d{10}$/.test(d) ? `0${d.slice(2, 5)} ${d.slice(5)}` : String(phone || "");
  };

  // The text a shop gives its Rawalpindi suppliers.
  function hubLabel(shop, hubAddress, businessNumber) {
    return [
      "Baltistan Cargo – Rawalpindi hub",
      hubAddress ? hubAddress : `Hub address: ask on WhatsApp ${localPhone(businessNumber)}`,
      `FOR: ${shop.shopName}${shop.town ? ", " + shop.town : ""}`,
      `Code: ${hubCode(shop.phone)}`,
      `Phone: ${localPhone(shop.phone)}`,
    ].join("\n");
  }

  function buildHubSignup(shop) {
    return [
      "*Rawalpindi address signup*",
      `Shop: ${shop.shopName}`,
      `Owner: ${shop.ownerName || ""}`,
      `Phone: ${shop.phone}`,
      `Town: ${shop.town || ""}`,
      `Code: ${hubCode(shop.phone)}`,
    ].join("\n");
  }

  function parseHubSignup(text) {
    const t = String(text ?? "");
    if (!/Rawalpindi address signup/i.test(t)) return null;
    const field = (label) => {
      const m = t.match(new RegExp(`^[^\\w\\n]*${label}[ \\t]*:[ \\t]*(.*)$`, "im"));
      return m ? m[1].replace(/\*/g, "").trim() : "";
    };
    const shop = { shopName: field("Shop"), ownerName: field("Owner"), phone: field("Phone"), town: field("Town") };
    return shop.shopName && hubCode(shop.phone) ? { ...shop, code: hubCode(shop.phone) } : null;
  }

  // One booking that carries everything a shop has waiting at the hub up to Skardu.
  function consolidate(shop, parcels, rates, ref) {
    const kg = parcels.reduce((s, p) => s + num(p.kg), 0);
    const pieces = parcels.reduce((s, p) => s + (num(p.pieces) || 1), 0);
    const suppliers = [...new Set(parcels.map((p) => p.supplier).filter(Boolean))];
    const b = {
      ref, dir: "up", business: shop.shopName, name: shop.ownerName || shop.shopName, phone: shop.phone,
      goods: `Hub consolidation: ${parcels.length} parcels, ${pieces} pieces${suppliers.length ? " from " + suppliers.join(", ") : ""}`,
      kg, cod: 0, pickupAddress: "", delivery: false, deliveryAddress: "",
      receiverName: shop.ownerName || shop.shopName, receiverPhone: shop.phone, hubCode: hubCode(shop.phone),
    };
    b.total = quote({ dir: "up", kg, cod: 0, pickup: false, delivery: false }, rates).total;
    return b;
  }

  /* ---------- Handover code ---------- */

  // 4-digit code from the booking ref and a secret only the two handlers know. Either end can
  // check it offline without syncing, and it never needs to be written on the manifest.
  async function handoverCode(ref, secret) {
    if (!ref || !secret) return null;
    const subtle = (globalThis.crypto || {}).subtle;
    if (!subtle) return null;
    const enc = new TextEncoder();
    const key = await subtle.importKey("raw", enc.encode(String(secret)), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
    const sig = new DataView(await subtle.sign("HMAC", key, enc.encode(String(ref).trim().toUpperCase())));
    return String(sig.getUint32(0) % 10000).padStart(4, "0");
  }

  function handoverMessage(b, code, brandName) {
    const cash = num(b.cod) ? ` and pay Rs ${num(b.cod).toLocaleString("en-PK")}` : "";
    const cashUr = num(b.cod) ? ` اور ${num(b.cod).toLocaleString("en-PK")} روپے ادا کریں` : "";
    return [
      `${brandName || "Baltistan Cargo"}: your handover code for ${b.ref} is ${code}.`,
      `Give it to our staff only when you receive your goods${cash}. Never share it before.`,
      `آپ کا حوالگی کوڈ ${code} ہے۔ یہ کوڈ صرف سامان ملنے پر ہمارے عملے کو دیں${cashUr}۔ اس سے پہلے کسی کو نہ بتائیں۔`,
    ].join("\n");
  }

  const rs = (n) => "Rs " + Math.round(n).toLocaleString("en-PK");

  return { DIRECTIONS, STATUSES, quote, normalizePhone, makeRef, buildMessage, parseMessage, loadPnl, monthSummary, customerSummary, buildSms, parseSms, parseLooseSms, smsLink,
    hubCode, localPhone, hubLabel, buildHubSignup, parseHubSignup, consolidate, handoverCode, handoverMessage, rs, num };
});
