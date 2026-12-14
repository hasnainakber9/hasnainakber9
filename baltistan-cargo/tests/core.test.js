const test = require("node:test");
const assert = require("node:assert/strict");
const BC = require("../core.js");

const rates = { perKg: { up: 45, down: 23 }, minCharge: 500, doorPickup: 200, doorDelivery: 200, codPct: 0.03, codMin: 100 };

test("quote: per-kg freight plus fees", () => {
  const q = BC.quote({ dir: "up", kg: 50, pickup: true, delivery: true, cod: 10000 }, rates);
  assert.deepEqual(q, { kg: 50, cod: 10000, freight: 2250, pickup: 200, delivery: 200, codFee: 300, total: 2950 });
});

test("quote: minimum charge, minimum COD fee, and direction rate", () => {
  assert.equal(BC.quote({ dir: "up", kg: 5 }, rates).freight, 500);
  assert.equal(BC.quote({ dir: "down", kg: 100 }, rates).freight, 2300);
  assert.equal(BC.quote({ dir: "up", kg: 20, cod: 1000 }, rates).codFee, 100);
});

test("quote: no weight means nothing is charged", () => {
  assert.equal(BC.quote({ dir: "up", kg: "", pickup: true, cod: 5000 }, rates).total, 0);
  assert.equal(BC.quote({ dir: "up", kg: -4 }, rates).total, 0);
});

test("normalizePhone handles common Pakistani formats", () => {
  for (const p of ["0300 1234567", "+92 300 1234567", "923001234567", "3001234567", "0092-300-1234567"])
    assert.equal(BC.normalizePhone(p), "923001234567", p);
  assert.equal(BC.normalizePhone("12345"), "");
});

test("makeRef encodes direction and date", () => {
  assert.equal(BC.makeRef("down", new Date(2026, 10, 30), () => 0), "BC-D-261130-AAAA");
  assert.match(BC.makeRef("up"), /^BC-U-\d{6}-[A-Z2-9]{4}$/);
});

test("booking message round-trips through parseMessage", () => {
  const b = {
    ref: "BC-D-261130-7K2Q", dir: "down", name: "Ali Raza", phone: "0300 1234567", goods: "Dried apricots: 4 cartons",
    kg: 120, pickup: true, pickupAddress: "Hussaini Chowk, Skardu", delivery: false, cod: 25000, total: 3710,
    receiverName: "Sana Bibi", receiverPhone: "0312 7654321", deliveryAddress: "",
  };
  const p = BC.parseMessage(BC.buildMessage(b));
  assert.equal(p.ref, b.ref);
  assert.equal(p.dir, "down");
  assert.equal(p.name, b.name);
  assert.equal(p.goods, b.goods);
  assert.equal(p.kg, 120);
  assert.equal(p.pickup, true);
  assert.equal(p.pickupAddress, "Hussaini Chowk, Skardu");
  assert.equal(p.delivery, false);
  assert.equal(p.cod, 25000);
  assert.equal(p.quotedTotal, 3710);
  assert.equal(p.receiverName, "Sana Bibi");
  assert.equal(p.receiverPhone, "0312 7654321");
  assert.equal(p.deliveryAddress, "");
});

test("receiver address round-trips with door delivery", () => {
  const p = BC.parseMessage(BC.buildMessage({ ref: "BC-U-261130-AAAA", dir: "up", name: "A", phone: "1", goods: "g", kg: 5,
    delivery: true, deliveryAddress: "Satellite Town, Rawalpindi", receiverName: "B", receiverPhone: "2", total: 700 }));
  assert.equal(p.delivery, true);
  assert.equal(p.deliveryAddress, "Satellite Town, Rawalpindi");
  assert.equal(p.name, "A");
  assert.equal(p.phone, "1");
});

test("messages sent before receiver fields existed still parse", () => {
  const old = "Ref: BC-U-261130-OLD1\nRoute: Rawalpindi → Skardu\nName: A\nPhone: 1\nDoor delivery: Yes — Old Address\nWeight (kg): 3";
  const p = BC.parseMessage(old);
  assert.equal(p.delivery, true);
  assert.equal(p.deliveryAddress, "Old Address");
  assert.equal(p.receiverName, "");
});

test("parseMessage rejects text without a ref and tolerates surrounding chatter", () => {
  assert.equal(BC.parseMessage("salam, rate kya hai?"), null);
  const p = BC.parseMessage("[10:02, 30/11] Ali: *Baltistan Cargo booking*\nRef: BC-U-261130-ABCD\nRoute: Rawalpindi → Skardu\nWeight (kg): 40\n");
  assert.equal(p.ref, "BC-U-261130-ABCD");
  assert.equal(p.dir, "up");
  assert.equal(p.kg, 40);
});

test("loadPnl matches the worked model: 30% gross margin keeps about Rs 9 per kg", () => {
  const bookings = [{ kg: 1000, total: 42857 }];
  const p = BC.loadPnl(bookings, { ratePerKg: 30 }, { handlingPerKg: 3, lossPct: 0.02 });
  assert.equal(p.trucker, 30000);
  assert.equal(p.handling, 3000);
  assert.equal(p.lossAllowance, 857);
  assert.equal(p.profit, 9000);
});

test("monthSummary: fixed costs and break-even volume", () => {
  const costs = { handlingPerKg: 3, lossPct: 0.02, fixedMonthly: 75000 };
  const loads = [
    { id: "L1", date: "2026-11-05", ratePerKg: 30 },
    { id: "L2", date: "2026-12-01", ratePerKg: 30 },
  ];
  const bookings = [
    { loadId: "L1", kg: 1000, total: 42857 },
    { loadId: "L2", kg: 9999, total: 1 },
  ];
  const s = BC.monthSummary(loads, bookings, costs, "2026-11");
  assert.equal(s.loads, 1);
  assert.equal(s.kg, 1000);
  assert.equal(s.net, 9000 - 75000);
  assert.equal(s.breakEvenKg, 8334);
  assert.equal(BC.monthSummary([], [], costs, "2026-11").breakEvenKg, null);
});

test("business name round-trips through the message", () => {
  const p = BC.parseMessage(BC.buildMessage({ ref: "BC-U-261130-BIZ1", dir: "up", business: "Karakoram Traders", name: "Ali", phone: "1", goods: "g", kg: 5, total: 700 }));
  assert.equal(p.business, "Karakoram Traders");
  assert.equal(p.name, "Ali");
  assert.equal(BC.parseMessage("Ref: BC-U-1\nName: A").business, "");
});

test("customerSummary groups by business, else by person and phone", () => {
  const bookings = [
    { created: "2026-11-02", business: "Karakoram Traders", name: "Ali", phone: "0300 1111111", kg: 100, total: 4500, paid: true },
    { created: "2026-11-09", business: "karakoram traders", name: "Sajid", phone: "0300 2222222", kg: 200, total: 9000, paid: false },
    { created: "2026-11-10", name: "Zehra", phone: "0300 3333333", kg: 20, total: 900, paid: false, status: "Delivered", cod: 5000 },
    { created: "2026-11-11", name: "Zehra", phone: "+92 300 3333333", kg: 10, total: 500, paid: true },
    { created: "2026-10-30", business: "Karakoram Traders", name: "Ali", kg: 999, total: 1 },
  ];
  const rows = BC.customerSummary(bookings, "2026-11");
  assert.equal(rows.length, 2);
  assert.deepEqual(
    { label: rows[0].label, bookings: rows[0].bookings, kg: rows[0].kg, sales: rows[0].sales, unpaid: rows[0].unpaid, isBusiness: rows[0].isBusiness },
    { label: "Karakoram Traders", bookings: 2, kg: 300, sales: 13500, unpaid: 9000, isBusiness: true });
  assert.equal(rows[1].label, "Zehra");
  assert.equal(rows[1].bookings, 2);
  assert.equal(rows[1].codHeld, 5000);
});

test("SMS booking round-trips and survives pipes and line breaks in what people type", () => {
  const b = { ref: "BC-D-261130-SMS1", dir: "down", kg: 120, total: 3710, cod: 25000, name: "Ali | Raza", phone: "0300 1234567",
    business: "Karakoram Traders", goods: "Apricots\n4 cartons", receiverName: "Sana", receiverPhone: "0312 7654321",
    delivery: true, deliveryAddress: "Satellite Town, Rawalpindi", pickup: true, pickupAddress: "Hussaini Chowk, Skardu" };
  const sms = BC.buildSms(b);
  assert.ok(!sms.includes("\n"));
  const p = BC.parseMessage("Fwd from +92300...: " + sms);
  assert.equal(p.viaSms, true);
  assert.equal(p.ref, b.ref);
  assert.equal(p.dir, "down");
  assert.equal(p.kg, 120);
  assert.equal(p.quotedTotal, 3710);
  assert.equal(p.cod, 25000);
  assert.equal(p.name, "Ali Raza");
  assert.equal(p.goods, "Apricots 4 cartons");
  assert.equal(p.business, "Karakoram Traders");
  assert.equal(p.receiverName, "Sana");
  assert.equal(p.delivery, true);
  assert.equal(p.deliveryAddress, "Satellite Town, Rawalpindi");
  assert.equal(p.pickup, true);
  assert.equal(p.pickupAddress, "Hussaini Chowk, Skardu");
});

test("SMS is far shorter than the WhatsApp message", () => {
  const b = { ref: "BC-U-261130-AAAA", dir: "up", kg: 50, total: 2250, name: "Ali", phone: "0300 1234567", goods: "Cloth",
    receiverName: "Sana", receiverPhone: "0312 7654321" };
  const sms = BC.buildSms(b);
  assert.ok(sms.length < 120, sms.length);
  assert.ok(sms.length < BC.buildMessage(b).length / 2);
  assert.equal(BC.smsLink("923484546990", "x y"), "sms:+923484546990?&body=x%20y");
});

test("hand-typed SMS from the printed card is read", () => {
  const p = BC.parseMessage("BC Skardu 50kg dried apricots / Ali 0300 1234567 / to Sana 03127654321");
  assert.equal(p.handTyped, true);
  assert.equal(p.dir, "down");
  assert.equal(p.kg, 50);
  assert.equal(p.goods, "dried apricots");
  assert.equal(p.name, "Ali");
  assert.equal(p.phone, "03001234567");
  assert.equal(p.receiverName, "Sana");
  assert.equal(p.receiverPhone, "03127654321");
  assert.match(p.ref, /^BC-D-/);
});

test("hand-typed SMS in Urdu, going up", () => {
  const p = BC.parseMessage("BC پنڈی 20 کلو کپڑا / علی 03001234567 / وصول کنندہ ثنا 03127654321");
  assert.equal(p.dir, "up");
  assert.equal(p.kg, 20);
  assert.equal(p.goods, "کپڑا");
  assert.equal(p.name, "علی");
  assert.equal(p.receiverName, "ثنا");
  assert.equal(p.receiverPhone, "03127654321");
});

test("hand-typed parser leaves full messages, compact SMS and chatter alone", () => {
  assert.equal(BC.parseMessage("BC1|BC-U-261130-AAAA|U|5|700|0|A|1||g|B|2|0||0|").handTyped, undefined);
  assert.equal(BC.parseMessage("*Baltistan Cargo booking*\nRef: BC-U-1\nWeight (kg): 5").handTyped, undefined);
  assert.equal(BC.parseMessage("BC rate kya hai?"), null);
  assert.equal(BC.parseMessage("salam"), null);
});

test("hub code is the shop's own number, in any format", () => {
  assert.equal(BC.hubCode("0345 4546990"), "BC-345-4546990");
  assert.equal(BC.hubCode("+92 345 4546990"), "BC-345-4546990");
  assert.equal(BC.hubCode("051 1234567"), "");
  assert.equal(BC.hubCode(""), "");
  assert.equal(BC.localPhone("923454546990"), "0345 4546990");
});

test("hub label and signup message", () => {
  const shop = { shopName: "Karakoram Traders", ownerName: "Ali", phone: "03454546990", town: "Skardu" };
  const noAddr = BC.hubLabel(shop, "", "923484546990");
  assert.match(noAddr, /Hub address: ask on WhatsApp 0348 4546990/);
  assert.match(noAddr, /FOR: Karakoram Traders, Skardu/);
  assert.match(noAddr, /Code: BC-345-4546990/);
  assert.match(BC.hubLabel(shop, "Shop 4, Pir Wadhai Road", "923484546990"), /^Baltistan Cargo – Rawalpindi hub\nShop 4, Pir Wadhai Road/);
  const parsed = BC.parseHubSignup("hi\n" + BC.buildHubSignup(shop));
  assert.deepEqual(parsed, { ...shop, code: "BC-345-4546990" });
  assert.equal(BC.parseHubSignup("Rawalpindi address signup\nShop: X\nPhone: 123"), null);
  assert.equal(BC.parseHubSignup("hello"), null);
  // a signup is not mistaken for a booking
  assert.equal(BC.parseMessage(BC.buildHubSignup(shop)), null);
});

test("consolidate bundles a shop's parcels into one priced booking", () => {
  const rates = { perKg: { up: 45, down: 23 }, minCharge: 500, doorPickup: 200, doorDelivery: 200, codPct: 0.03, codMin: 100 };
  const shop = { shopName: "Karakoram Traders", ownerName: "Ali", phone: "03454546990" };
  const b = BC.consolidate(shop, [
    { supplier: "Raja Bazaar Hardware", pieces: 3, kg: 40 },
    { supplier: "Daraz", pieces: 1, kg: 2 },
    { supplier: "Raja Bazaar Hardware", pieces: 2, kg: 18 },
  ], rates, "BC-U-261130-HUB1");
  assert.equal(b.kg, 60);
  assert.equal(b.total, 2700);
  assert.equal(b.dir, "up");
  assert.equal(b.goods, "Hub consolidation: 3 parcels, 6 pieces from Raja Bazaar Hardware, Daraz");
  assert.equal(b.receiverPhone, "03454546990");
  assert.equal(b.hubCode, "BC-345-4546990");
});

test("handover code is 4 digits, stable for a ref and secret, and changes with either", async () => {
  const a = await BC.handoverCode("BC-U-261130-AAAA", "pindi-skardu-secret");
  assert.match(a, /^\d{4}$/);
  assert.equal(await BC.handoverCode("bc-u-261130-aaaa ", "pindi-skardu-secret"), a);
  assert.notEqual(await BC.handoverCode("BC-U-261130-AAAB", "pindi-skardu-secret"), a);
  assert.notEqual(await BC.handoverCode("BC-U-261130-AAAA", "other-secret"), a);
  assert.equal(await BC.handoverCode("BC-U-261130-AAAA", ""), null);
});

test("handover message mentions cash only when there is cash to collect", () => {
  const m1 = BC.handoverMessage({ ref: "BC-U-1", cod: 0 }, "0427", "Baltistan Cargo");
  assert.match(m1, /code for BC-U-1 is 0427/);
  assert.doesNotMatch(m1, /pay Rs/);
  assert.match(BC.handoverMessage({ ref: "BC-U-1", cod: 25000 }, "0427"), /pay Rs 25,000/);
});
