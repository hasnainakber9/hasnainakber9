// Customer page text in English and Urdu. {name} placeholders are filled by t().
// The WhatsApp booking message itself stays in English so the operator board can read it back.
(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.BC_I18N = api;
})(typeof self !== "undefined" ? self : this, function () {
  const STRINGS = {
    en: {
      pageTitle: "Baltistan Cargo: Rawalpindi ⇄ Skardu",
      switchTo: "اردو",
      switchLabel: "Switch to Urdu",
      lane: "Rawalpindi ⇄ Skardu",
      title: "Send goods between Rawalpindi and Skardu",
      intro: "Get your price now, then book on WhatsApp. We collect, load on the next truck and hand over at the other end.",
      step1: "1. What are you sending?",
      routeLabel: "Route",
      up: "Rawalpindi → Skardu",
      down: "Skardu → Rawalpindi",
      kg: "Weight in kg",
      kgPh: "e.g. 50",
      goods: "Goods",
      goodsPh: "e.g. 4 cartons dried apricots",
      pickup: "Collect from my address ({fee})",
      pickupAddress: "Pickup address",
      delivery: "Deliver to the receiver's door ({fee})",
      step3: "3. Receiver",
      receiverName: "Receiver's name",
      receiverPhone: "Receiver's mobile number",
      receiverAddressReq: "Receiver's address",
      receiverAddressOpt: "Receiver's address (optional)",
      receiverCollects: "Without door delivery, the receiver collects from our office. We call them when the goods arrive.",
      errReceiverName: "Enter the receiver's name.",
      errReceiverPhone: "Enter the receiver's mobile number, like 0300 1234567.",
      cod: "Cash to collect from the receiver, in Rs (optional)",
      codNote: "We collect the cash and send it to you. Fee: {pct}% of the amount, minimum {min}.",
      step2: "2. Your details",
      name: "Your name",
      phone: "Mobile number",
      price: "Your price",
      enterWeight: "Enter the weight to see your price",
      freight: "Freight: {kg} kg × {rate}",
      freightMin: "Freight (minimum charge)",
      pickupLine: "Pickup from your address",
      deliveryLine: "Delivery to the door",
      codLine: "Cash collection fee on {cod}",
      total: "Total",
      book: "Book on WhatsApp",
      bookNote: "This opens WhatsApp with your booking written out. Press send to confirm.",
      how: "How it works",
      how1: "Send the booking on WhatsApp. We reply with the drop-off point or pickup time.",
      how2: "We weigh the goods at handover. The final price uses the weighed kg.",
      how3: "You get a WhatsApp update when the truck leaves and when the goods arrive.",
      noticeTitle: "Good to know.",
      notice: "The Skardu road closes at times for landslides and floods. When it does, goods wait safely and we message you with the new date. We do not carry fuel, weapons, live animals or anything illegal.",
      errKg: "Enter the weight in kg.",
      errGoods: "Tell us what the goods are.",
      errPickup: "Enter the pickup address.",
      errDelivery: "Enter the receiver's address for door delivery.",
      errName: "Enter your name.",
      errPhone: "Enter a valid mobile number, like 0300 1234567.",
      money: "Rs {n}",
    },
    ur: {
      pageTitle: "بلتستان کارگو: راولپنڈی ⇄ سکردو",
      switchTo: "English",
      switchLabel: "انگریزی میں دیکھیں",
      lane: "راولپنڈی ⇄ سکردو",
      title: "راولپنڈی اور سکردو کے درمیان سامان بھیجیں",
      intro: "ابھی اپنا کرایہ معلوم کریں، پھر واٹس ایپ پر بکنگ کریں۔ ہم سامان لیتے ہیں، اگلے ٹرک پر لوڈ کرتے ہیں اور دوسری طرف حوالے کرتے ہیں۔",
      step1: "1۔ آپ کیا بھیج رہے ہیں؟",
      routeLabel: "راستہ",
      up: "راولپنڈی ← سکردو",
      down: "سکردو ← راولپنڈی",
      kg: "وزن (کلو)",
      kgPh: "مثلاً 50",
      goods: "سامان",
      goodsPh: "مثلاً خشک خوبانی کے 4 کارٹن",
      pickup: "میرے پتے سے سامان اٹھائیں ({fee})",
      pickupAddress: "سامان اٹھانے کا پتہ",
      delivery: "وصول کنندہ کے دروازے تک پہنچائیں ({fee})",
      step3: "3۔ وصول کنندہ",
      receiverName: "وصول کنندہ کا نام",
      receiverPhone: "وصول کنندہ کا موبائل نمبر",
      receiverAddressReq: "وصول کنندہ کا پتہ",
      receiverAddressOpt: "وصول کنندہ کا پتہ (اختیاری)",
      receiverCollects: "دروازے تک ڈلیوری کے بغیر وصول کنندہ ہمارے دفتر سے سامان لے گا۔ سامان پہنچنے پر ہم انہیں فون کریں گے۔",
      errReceiverName: "وصول کنندہ کا نام درج کریں۔",
      errReceiverPhone: "وصول کنندہ کا موبائل نمبر درج کریں، جیسے 0300 1234567۔",
      cod: "وصول کنندہ سے لی جانے والی رقم، روپے میں (اختیاری)",
      codNote: "ہم یہ رقم وصول کر کے آپ کو بھیج دیتے ہیں۔ فیس: رقم کا {pct}٪، کم از کم {min}۔",
      step2: "2۔ آپ کی تفصیلات",
      name: "آپ کا نام",
      phone: "موبائل نمبر",
      price: "آپ کا کرایہ",
      enterWeight: "کرایہ دیکھنے کے لیے وزن درج کریں",
      freight: "کرایہ: {kg} کلو × {rate}",
      freightMin: "کرایہ (کم از کم چارج)",
      pickupLine: "آپ کے پتے سے سامان اٹھانا",
      deliveryLine: "دروازے تک ڈلیوری",
      codLine: "{cod} کی وصولی کی فیس",
      total: "کل",
      book: "واٹس ایپ پر بکنگ کریں",
      bookNote: "اس سے واٹس ایپ کھلے گا جس میں آپ کی بکنگ لکھی ہوگی۔ تصدیق کے لیے بھیجیں دبائیں۔",
      how: "طریقۂ کار",
      how1: "واٹس ایپ پر بکنگ بھیجیں۔ ہم آپ کو سامان چھوڑنے کی جگہ یا اٹھانے کا وقت بتائیں گے۔",
      how2: "حوالگی کے وقت ہم سامان کا وزن کرتے ہیں۔ حتمی کرایہ اسی وزن کے مطابق ہوگا۔",
      how3: "ٹرک روانہ ہونے اور سامان پہنچنے پر آپ کو واٹس ایپ پر اطلاع ملے گی۔",
      noticeTitle: "ضروری بات۔",
      notice: "سکردو روڈ کبھی کبھار لینڈ سلائیڈنگ اور سیلاب کی وجہ سے بند ہو جاتی ہے۔ ایسی صورت میں سامان محفوظ رہتا ہے اور ہم آپ کو نئی تاریخ بتا دیتے ہیں۔ ہم ایندھن، اسلحہ، زندہ جانور یا کوئی غیر قانونی چیز نہیں لے جاتے۔",
      errKg: "کلو میں وزن درج کریں۔",
      errGoods: "بتائیں کہ سامان کیا ہے۔",
      errPickup: "سامان اٹھانے کا پتہ درج کریں۔",
      errDelivery: "دروازے تک ڈلیوری کے لیے وصول کنندہ کا پتہ درج کریں۔",
      errName: "اپنا نام درج کریں۔",
      errPhone: "درست موبائل نمبر درج کریں، جیسے 0300 1234567۔",
      money: "{n} روپے",
    },
  };

  const LANGS = Object.keys(STRINGS);

  function t(lang, key, vars) {
    const table = STRINGS[lang] || STRINGS.en;
    const text = table[key] ?? STRINGS.en[key] ?? key;
    return text.replace(/\{(\w+)\}/g, (m, name) => (vars && name in vars ? String(vars[name]) : m));
  }

  const money = (lang, n) => t(lang, "money", { n: Math.round(n).toLocaleString("en-PK") });

  // ?lang= in the link wins, then the visitor's saved choice, then the browser language.
  function pickLang(search, saved, browser) {
    const fromUrl = new URLSearchParams(search || "").get("lang");
    if (LANGS.includes(fromUrl)) return fromUrl;
    if (LANGS.includes(saved)) return saved;
    return /^ur\b/i.test(browser || "") ? "ur" : "en";
  }

  return { STRINGS, LANGS, t, money, pickLang };
});
