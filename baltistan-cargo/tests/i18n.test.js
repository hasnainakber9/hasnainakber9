const test = require("node:test");
const assert = require("node:assert/strict");
const I = require("../i18n.js");

test("Urdu and English have the same keys and placeholders", () => {
  const en = I.STRINGS.en, ur = I.STRINGS.ur;
  assert.deepEqual(Object.keys(ur).sort(), Object.keys(en).sort());
  const vars = (s) => (s.match(/\{\w+\}/g) || []).sort();
  for (const k of Object.keys(en)) assert.deepEqual(vars(ur[k]), vars(en[k]), k);
});

test("t fills placeholders and falls back to English", () => {
  assert.equal(I.t("ur", "freight", { kg: 50, rate: "45 روپے" }), "کرایہ: 50 کلو × 45 روپے");
  assert.equal(I.t("xx", "total"), "Total");
  assert.equal(I.money("en", 2950), "Rs 2,950");
  assert.equal(I.money("ur", 2950), "2,950 روپے");
});

test("pickLang: link beats saved choice beats browser", () => {
  assert.equal(I.pickLang("?lang=ur", "en", "en-US"), "ur");
  assert.equal(I.pickLang("?lang=fr", "ur", "en-US"), "ur");
  assert.equal(I.pickLang("", null, "ur-PK"), "ur");
  assert.equal(I.pickLang("", null, "en-PK"), "en");
});
