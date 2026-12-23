// Screens. Every value typed by a person goes in with textContent or .value, never as markup.
const $ = s => document.querySelector(s);
const el = (tag, props = {}, ...kids) => {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (v == null || v === false) continue;
    if (k === "class") n.className = v; else if (k.startsWith("on")) n.addEventListener(k.slice(2), v);
    else if (k in n && k !== "list" && k !== "form") n[k] = v; else n.setAttribute(k, v === true ? "" : v);
  }
  n.append(...kids.flat(9).filter(k => k != null && k !== false)); return n;
};

const TEXT = {
  en: {
    app: "Story recorder", other: "اردو", back: "Back", save: "Save", next: "Next", cancel: "Cancel", yes: "Yes", no: "No",
    tagline: "Record elders' stories and words in your own language. Everything stays on this phone.",
    newPerson: "New storyteller", people: "Storytellers", none: "No recordings yet. Sit with someone who knows a story, then press the button above.",
    saveAll: "Save everything to a file", settings: "Settings", help: "How to record well",
    recs: n => (n === 1 ? "1 recording" : n + " recordings"),
    step1: "Ask first", askHow: lang => `Say this in ${lang || "your language"}, in your own words. Let them ask questions.`,
    consent: "We are collecting stories in our language so that children can hear them. I will record your voice on this phone. You choose who may hear it. People who know you may recognise your voice. You can stop at any time, and later you can ask us to delete it.",
    who: "Who may hear it?", open: "Everyone", openD: "School, internet, radio, anywhere", community: "Our community only", communityD: "People from here and their families", family: "My family only", familyD: "Nobody else",
    showName: "May we say your name?", child: "Is the speaker younger than 18?", guardian: "Name of the parent or guardian who agreed",
    agree: "Record the agreement", agreeD: "Ask them to say their name and that they agree. Ten seconds is enough.", agreeWitness: "They agreed, but not on a recording",
    agreed: "Agreement recorded", agreedW: "Agreed in person", needAgree: "First record or mark the agreement.", needGuardian: "For a child, a parent or guardian must agree. Write their name.",
    step2: "About the storyteller", name: "Name", nameWarn: "Only you will see it, in the private folder.", village: "Village", district: "District", age: "Age", ages: ["Under 18", "18 to 29", "30 to 44", "45 to 59", "60 to 74", "75 or older"],
    gender: "Gender", genders: ["Woman", "Man", "Other", "Prefer not to say"], langs: "Other languages they speak", recordist: "Your name (the person recording)", needName: "Write a name.",
    recordStory: "Record a story", recordWords: "Record 100 words", stories: "Recordings", words: "Words", write: "Listen and write", shareIs: "May be heard by",
    delPerson: "Delete this person and all recordings", delPersonQ: "Delete this storyteller and every recording of them? This cannot be undone.", delRec: "Delete this recording?", del: "Delete",
    title: "What is it about?", titleHint: "For example: the winter of the big avalanche", kind: "What kind?", kinds: { story: "Old tale", memory: "Memory from life", song: "Song", saying: "Proverb or riddle", howto: "How something is done", talk: "Conversation" },
    start: "Start recording", stop: "Stop and save", pause: "Pause", resume: "Continue", quiet: "Too quiet. Move the phone closer.", good: "Good sound", loud: "Too loud. Move the phone back a little.", wait: "Waiting for sound",
    saving: "Saving", lostMic: "The phone took the microphone away, perhaps for a call. What was recorded is saved.", noMic: "The microphone is not available here. Allow it in the browser's settings, or open the page in Chrome.", full: "The phone is out of space. Save your recordings to a file, delete some, and try again.",
    recovered: n => (n === 1 ? "The phone stopped during one recording. It was saved up to that point." : `The phone stopped during ${n} recordings. They were saved up to that point.`),
    wordsHow: "Point at the thing if you can. Press, let them say the word three times, press again.", tap: "Record", tapStop: "Stop", again: "Again", wordWrite: "Write it, if you know how",
    writeHow: "The story is cut at the pauses. Listen to a line, then write what was said and what it means.", cut: "Cutting the story into lines", said: "What was said", means: "What it means", play: "Play", stopPlay: "Stop", join: "Join with next line", letters: "Letters", playAll: "Play all", empty: "No speech was found in this recording.",
    settingsT: "Settings", langName: "Name of the language", iso: "ISO 639-3 code", myConsent: "Your own consent words (shown instead of ours)", lettersSet: "Extra letters for the keyboard bar, with spaces between them",
    saveT: "Save to a file", saveHow: "You get one zip file. Inside, stories for everyone, for the community and for the family are in separate folders. Copy it to a computer or a memory card as soon as you can.", making: "Preparing", saved: "File ready", saveNo: "The file was not saved.", tooBig: "This is more than 4 GB. Save one storyteller at a time.", saveOne: "Save this storyteller to a file", size: "About",
    space: (used, free) => `Used: ${used}. Free on this phone: ${free}.`, tips: ["Choose a quiet room. Turn off fans, television and generators.", "Put the phone on a cloth, about a hand's length from the mouth. Turn on airplane mode, so no call can break in.", "Ask one open question, then stay silent. Nod, do not say yes.", "Let them finish, even if they wander. That is often the best part.", "At the end, play a little of it back to them. They will enjoy it, and you will know it worked.", "Save everything to a file the same day."],
  },
  ur: {
    app: "کہانی ریکارڈر", other: "English", back: "واپس", save: "محفوظ کریں", next: "آگے", cancel: "منسوخ", yes: "ہاں", no: "نہیں",
    tagline: "اپنی زبان میں بزرگوں کی کہانیاں اور الفاظ ریکارڈ کریں۔ سب کچھ اسی فون میں رہتا ہے۔",
    newPerson: "نیا کہانی سنانے والا", people: "کہانی سنانے والے", none: "ابھی کوئی ریکارڈنگ نہیں۔ کسی ایسے شخص کے پاس بیٹھیں جسے کہانی یاد ہو، پھر اوپر والا بٹن دبائیں۔",
    saveAll: "سب کچھ فائل میں محفوظ کریں", settings: "ترتیبات", help: "اچھی ریکارڈنگ کیسے کریں",
    recs: n => n + " ریکارڈنگ",
    step1: "پہلے اجازت لیں", askHow: () => "یہ بات اپنی زبان میں، اپنے الفاظ میں کہیں۔ انہیں سوال پوچھنے دیں۔",
    consent: "ہم اپنی زبان کی کہانیاں جمع کر رہے ہیں تاکہ بچے انہیں سن سکیں۔ میں اس فون پر آپ کی آواز ریکارڈ کروں گا یا کروں گی۔ آپ طے کریں گے کہ اسے کون سن سکتا ہے۔ جاننے والے آپ کی آواز پہچان سکتے ہیں۔ آپ کسی بھی وقت رک سکتے ہیں، اور بعد میں ہم سے اسے مٹانے کا کہہ سکتے ہیں۔",
    who: "اسے کون سن سکتا ہے؟", open: "سب لوگ", openD: "اسکول، انٹرنیٹ، ریڈیو، ہر جگہ", community: "صرف ہمارے علاقے کے لوگ", communityD: "یہاں کے لوگ اور ان کے خاندان", family: "صرف میرا خاندان", familyD: "اور کوئی نہیں",
    showName: "کیا ہم آپ کا نام بتا سکتے ہیں؟", child: "کیا بولنے والے کی عمر 18 سال سے کم ہے؟", guardian: "اجازت دینے والے والدین یا سرپرست کا نام",
    agree: "رضامندی ریکارڈ کریں", agreeD: "ان سے کہیں کہ اپنا نام بتائیں اور کہیں کہ وہ راضی ہیں۔ دس سیکنڈ کافی ہیں۔", agreeWitness: "وہ راضی ہیں، مگر ریکارڈنگ پر نہیں",
    agreed: "رضامندی ریکارڈ ہو گئی", agreedW: "سامنے رضامندی دی", needAgree: "پہلے رضامندی ریکارڈ کریں یا نشان لگائیں۔", needGuardian: "بچے کے لیے والدین یا سرپرست کی اجازت ضروری ہے۔ ان کا نام لکھیں۔",
    step2: "کہانی سنانے والے کے بارے میں", name: "نام", nameWarn: "یہ صرف آپ کو نظر آئے گا، نجی فولڈر میں۔", village: "گاؤں", district: "ضلع", age: "عمر", ages: ["18 سے کم", "18 سے 29", "30 سے 44", "45 سے 59", "60 سے 74", "75 یا زیادہ"],
    gender: "جنس", genders: ["عورت", "مرد", "دیگر", "بتانا نہیں چاہتے"], langs: "اور کون سی زبانیں بولتے ہیں", recordist: "آپ کا نام (ریکارڈ کرنے والا)", needName: "نام لکھیں۔",
    recordStory: "کہانی ریکارڈ کریں", recordWords: "100 الفاظ ریکارڈ کریں", stories: "ریکارڈنگز", words: "الفاظ", write: "سنیں اور لکھیں", shareIs: "کون سن سکتا ہے",
    delPerson: "اس شخص اور تمام ریکارڈنگز کو مٹائیں", delPersonQ: "کیا اس شخص اور ان کی تمام ریکارڈنگز کو مٹا دیں؟ یہ واپس نہیں آئیں گی۔", delRec: "کیا یہ ریکارڈنگ مٹا دیں؟", del: "مٹائیں",
    title: "یہ کس بارے میں ہے؟", titleHint: "مثلاً: بڑے برفانی تودے والی سردی", kind: "کس قسم کی؟", kinds: { story: "پرانی کہانی", memory: "زندگی کی یاد", song: "گیت", saying: "کہاوت یا پہیلی", howto: "کوئی کام کیسے ہوتا ہے", talk: "بات چیت" },
    start: "ریکارڈنگ شروع کریں", stop: "روکیں اور محفوظ کریں", pause: "وقفہ", resume: "جاری رکھیں", quiet: "آواز ہلکی ہے۔ فون قریب کریں۔", good: "آواز اچھی ہے", loud: "آواز بہت تیز ہے۔ فون تھوڑا دور کریں۔", wait: "آواز کا انتظار",
    saving: "محفوظ ہو رہا ہے", lostMic: "فون نے مائیک بند کر دیا، شاید کال کی وجہ سے۔ جو ریکارڈ ہوا وہ محفوظ ہے۔", noMic: "مائیک دستیاب نہیں۔ براؤزر کی ترتیبات میں اجازت دیں، یا صفحہ کروم میں کھولیں۔", full: "فون میں جگہ نہیں رہی۔ ریکارڈنگز فائل میں محفوظ کریں، کچھ مٹائیں، اور دوبارہ کوشش کریں۔",
    recovered: n => `فون ${n} ریکارڈنگ کے دوران بند ہو گیا تھا۔ وہاں تک کی آواز محفوظ ہے۔`,
    wordsHow: "ہو سکے تو چیز کی طرف اشارہ کریں۔ بٹن دبائیں، لفظ تین بار بولنے دیں، پھر دبائیں۔", tap: "ریکارڈ", tapStop: "روکیں", again: "دوبارہ", wordWrite: "اگر لکھنا آتا ہو تو لکھیں",
    writeHow: "کہانی کو وقفوں پر کاٹا گیا ہے۔ ایک سطر سنیں، پھر لکھیں کہ کیا کہا گیا اور اس کا کیا مطلب ہے۔", cut: "کہانی کو سطروں میں بانٹا جا رہا ہے", said: "کیا کہا گیا", means: "اس کا مطلب", play: "سنیں", stopPlay: "روکیں", join: "اگلی سطر سے ملائیں", letters: "حروف", playAll: "پوری سنیں", empty: "اس ریکارڈنگ میں آواز نہیں ملی۔",
    settingsT: "ترتیبات", langName: "زبان کا نام", iso: "ISO 639-3 کوڈ", myConsent: "اجازت کے آپ کے اپنے الفاظ (ہمارے الفاظ کی جگہ)", lettersSet: "کی بورڈ کے اضافی حروف، درمیان میں خالی جگہ کے ساتھ",
    saveT: "فائل میں محفوظ کریں", saveHow: "آپ کو ایک زپ فائل ملے گی۔ اس میں سب کے لیے، علاقے کے لیے اور خاندان کے لیے کہانیاں الگ الگ فولڈر میں ہوں گی۔ جلد از جلد اسے کمپیوٹر یا میموری کارڈ پر منتقل کریں۔", making: "تیار ہو رہا ہے", saved: "فائل تیار ہے", saveNo: "فائل محفوظ نہیں ہوئی۔", tooBig: "یہ 4 جی بی سے زیادہ ہے۔ ایک وقت میں ایک شخص کی ریکارڈنگ محفوظ کریں۔", saveOne: "اس شخص کی ریکارڈنگز فائل میں محفوظ کریں", size: "تقریباً",
    space: (used, free) => `استعمال شدہ: ${used}۔ فون میں خالی جگہ: ${free}۔`, tips: ["خاموش کمرہ چنیں۔ پنکھا، ٹی وی اور جنریٹر بند کر دیں۔", "فون کو کپڑے پر رکھیں، منہ سے ایک بالشت دور۔ ایئرپلین موڈ آن کریں تاکہ کال بیچ میں نہ آئے۔", "ایک کھلا سوال پوچھیں، پھر خاموش رہیں۔ سر ہلائیں، ہاں ہاں نہ کہیں۔", "انہیں بات پوری کرنے دیں، چاہے بات کہیں اور نکل جائے۔ اکثر وہی سب سے اچھا حصہ ہوتا ہے۔", "آخر میں انہیں تھوڑا سا سنائیں۔ انہیں خوشی ہو گی، اور آپ کو یقین ہو جائے گا کہ ریکارڈ ہوا ہے۔", "سب کچھ اسی دن فائل میں محفوظ کریں۔"],
  },
};
const AGES = TEXT.en.ages, GENDERS = TEXT.en.genders;
const ICON = { mic: "M12 15a4 4 0 0 0 4-4V6a4 4 0 0 0-8 0v5a4 4 0 0 0 4 4Zm-7-4a7 7 0 0 0 14 0M12 18v4", back: "M15 5l-7 7 7 7", play: "M8 5v14l11-7z", stop: "M7 7h10v10H7z", save: "M12 4v11m0 0-5-5m5 5 5-5M5 20h14", pen: "M4 20l4-1L19 8l-3-3L5 16z", gear: "M4 7h10m4 0h2M4 17h4m4 0h8M16 5v4M10 15v4", list: "M5 7h.01M5 12h.01M5 17h.01M9 7h11M9 12h11M9 17h11", trash: "M5 7h14M10 7V4h4v3M7 7l1 13h8l1-13", check: "M5 13l4 4L19 7", ear: "M8 19a4 4 0 0 0 6 0c1-2 5-4 5-9a7 7 0 0 0-14 0m4 0a3 3 0 0 1 6 0c0 3-3 3-3 5" };
const icon = n => { const s = document.createElementNS("http://www.w3.org/2000/svg", "svg"); s.setAttribute("viewBox", "0 0 24 24"); s.setAttribute("aria-hidden", "true"); s.setAttribute("class", "i"); const p = document.createElementNS(s.namespaceURI, "path"); p.setAttribute("d", ICON[n]); if (n === "play" || n === "stop") p.setAttribute("class", "solid"); s.append(p); return s; };

let T = TEXT.en, ui = "en", lang = {}, live = null, sound = null;
const btn = (label, ic, on, cls = "") => el("button", { type: "button", class: "b " + cls, onclick: on }, ic && icon(ic), el("span", {}, label));
const field = (label, input, hint) => el("label", { class: "f" }, el("span", {}, label), input, hint && el("small", {}, hint));
const note = (text, cls = "") => el("p", { class: "note " + cls, role: "status" }, text);
const mb = n => (n > 1e9 ? (n / 1e9).toFixed(1) + " GB" : Math.max(1, Math.round(n / 1e6)) + " MB");
const toast = (t, bad) => { const n = $("#toast"); n.textContent = t; n.className = bad ? "on bad" : "on"; clearTimeout(toast.k); toast.k = setTimeout(() => (n.className = ""), 6000); };

function ask(text, yes) {
  return new Promise(ok => {
    const d = el("dialog", { onclose: () => { d.remove(); ok(d.returnValue === "yes"); } }, el("p", {}, text),
      el("div", { class: "row" }, btn(T.cancel, null, () => d.close("no"), "quiet"), btn(yes, null, () => d.close("yes"), "danger")));
    document.body.append(d); d.showModal();
  });
}
function screen(title, back, ...kids) {
  document.title = title; stopSound();
  $("#top").replaceChildren(back !== null ? el("button", { type: "button", class: "ib", "aria-label": T.back, onclick: () => go(back) }, icon("back")) : el("span", { class: "mark", "aria-hidden": "true" }),
    el("h1", {}, title), el("button", { type: "button", class: "lang", lang: ui === "en" ? "ur" : "en", onclick: async () => { ui = ui === "en" ? "ur" : "en"; await DB.set("ui", ui); route(); } }, T.other));
  $("#main").replaceChildren(...kids.flat(9).filter(Boolean)); window.scrollTo(0, 0);
}
const go = h => { if (location.hash === "#" + h) route(); else location.hash = h; };

// ---------- playing sound
async function playPart(rec, from, to, onEnd) {
  stopSound();
  const part = await samplesBetween(rec, from, to), ctx = new (window.AudioContext || window.webkitAudioContext)(), b = ctx.createBuffer(1, Math.max(1, part.length), rec.rate), d = b.getChannelData(0);
  for (let i = 0; i < part.length; i++) d[i] = part[i] / 32768;
  const s = ctx.createBufferSource(); s.buffer = b; s.connect(ctx.destination);
  const me = { stop() { if (sound !== me) return; sound = null; try { s.stop(); } catch { /* not started */ } ctx.close(); onEnd && onEnd(); } };
  s.onended = () => me.stop(); sound = me; await ctx.resume(); s.start(); return me;
}
function stopSound() { sound && sound.stop(); }
function playButton(rec, from, to, cls = "quiet small") {
  const b = btn(T.play, "play", async () => {
    if (b.dataset.on) return stopSound();
    b.dataset.on = 1; b.replaceChildren(icon("stop"), el("span", {}, T.stopPlay));
    try { await playPart(rec, from(), to(), off); } catch (e) { off(); throw e; }
  }, cls);
  const off = () => { delete b.dataset.on; b.replaceChildren(icon("play"), el("span", {}, T.play)); };
  return b;
}
const micError = e => (e && e.name === "QuotaExceededError" ? T.full : T.noMic);

// ---------- screens
async function home() {
  const people = (await DB.all("speakers")).sort((a, b) => b.created.localeCompare(a.created)), rows = [];
  for (const p of people) { const n = (await DB.recsOf(p.id)).filter(r => r.kind !== "consent").length; rows.push(el("a", { class: "card", href: "#person-" + p.id }, el("b", { dir: "auto" }, p.name), el("span", {}, [p.village, T.recs(n)].filter(Boolean).join(" · ")))); }
  screen(T.app, null,
    el("section", { class: "hero" }, el("p", {}, T.tagline), btn(T.newPerson, "mic", () => go("ask"), "main")),
    people.length ? [el("h2", {}, T.people), el("div", { class: "cards" }, rows)] : el("p", { class: "none" }, T.none),
    el("nav", { class: "foot" }, people.length ? btn(T.saveAll, "save", () => go("save")) : null, btn(T.help, "ear", () => go("help"), "quiet"), btn(T.settings, "gear", () => go("setup"), "quiet")));
}

let draft = null;
function choice(name, options, value, on) {
  return el("div", { class: options.some(o => o[2]) ? "choice" : "choice two", role: "radiogroup" }, options.map(([v, label, sub]) => el("label", {}, el("input", { type: "radio", name, value: v, checked: v === value, onchange: () => on(v) }), el("span", {}, el("b", {}, label), sub && el("small", {}, sub)))));
}
async function askScreen() {
  draft = draft || { id: uid(), share: null, showName: null, child: false, guardian: "", consentHow: null };
  const box = el("div", { class: "agree" }), g = el("div", { hidden: !draft.child }, field(T.guardian, el("input", { value: draft.guardian, dir: "auto", oninput: e => (draft.guardian = e.target.value) })));
  const show = () => box.replaceChildren(draft.consentHow
    ? note(draft.consentHow === "spoken" ? T.agreed : T.agreedW, "ok")
    : el("div", {}, btn(T.agree, "mic", record, "main"), el("p", { class: "hint" }, T.agreeD), btn(T.agreeWitness, "check", () => { draft.consentHow = "in person"; draft.consentAt = new Date().toISOString(); show(); }, "quiet")));
  async function record() {
    const t = el("b", { class: "time" }, "0:00"), r = new Recorder({ speaker: draft.id, kind: "consent", title: "consent" }, (_, s) => (t.textContent = clock(s)));
    try { await r.start(); } catch (e) { return toast(micError(e), true); }
    live = r; box.replaceChildren(el("div", { class: "live" }, t, btn(T.stop, "stop", async () => { live = null; if (await r.stop()) { draft.consentHow = "spoken"; draft.consentAt = r.rec.created; } show(); }, "rec")));
  }
  show();
  screen(T.step1, "", el("p", { class: "lead" }, T.askHow(lang.name)), el("blockquote", { dir: "auto" }, lang.consent || T.consent),
    el("h2", {}, T.who), choice("share", [["open", T.open, T.openD], ["community", T.community, T.communityD], ["family", T.family, T.familyD]], draft.share, v => (draft.share = v)),
    el("h2", {}, T.showName), choice("named", [["y", T.yes], ["n", T.no]], draft.showName == null ? "" : draft.showName ? "y" : "n", v => (draft.showName = v === "y")),
    el("h2", {}, T.child), choice("child", [["n", T.no], ["y", T.yes]], draft.child ? "y" : "n", v => { draft.child = v === "y"; g.hidden = !draft.child; }), g,
    box, btn(T.next, null, () => {
      if (!draft.share) return toast(T.who, true); if (draft.showName == null) return toast(T.showName, true);
      if (draft.child && !draft.guardian.trim()) return toast(T.needGuardian, true); if (!draft.consentHow) return toast(T.needAgree, true); $("#toast").className = ""; go("about");
    }, "main wide"));
}
const select = (labels, values, value) => el("select", {}, el("option", { value: "" }, ""), values.map((v, i) => el("option", { value: v, selected: v === value }, labels[i])));
async function aboutScreen() {
  if (!draft || !draft.consentHow) return go("ask");
  const f = { name: el("input", { dir: "auto", autocomplete: "off" }), village: el("input", { dir: "auto", value: await DB.setting("village", "") }), district: el("input", { dir: "auto", value: await DB.setting("district", "") }), age: select(T.ages, AGES, draft.child ? AGES[0] : ""), gender: select(T.genders, GENDERS), langs: el("input", { dir: "auto" }), recordist: el("input", { dir: "auto", value: await DB.setting("recordist", "") }) };
  screen(T.step2, "ask", field(T.name, f.name, draft.showName ? null : T.nameWarn), field(T.village, f.village), field(T.district, f.district), field(T.age, f.age), field(T.gender, f.gender), field(T.langs, f.langs), field(T.recordist, f.recordist),
    btn(T.save, "check", async () => {
      if (!f.name.value.trim()) return toast(T.needName, true);
      const n = 1 + (await DB.setting("count", 0)), v = Object.fromEntries(Object.entries(f).map(([k, x]) => [k, x.value.trim()]));
      await DB.set("count", n); for (const k of ["village", "district", "recordist"]) await DB.set(k, v[k]);
      await DB.put("speakers", { ...draft, ...v, code: (lang.iso || "sp") + pad(n, 3), created: new Date().toISOString() });
      const id = draft.id; draft = null; navigator.storage?.persist?.(); go("person-" + id);
    }, "main wide"));
}
async function person(id) {
  const p = await DB.get("speakers", id); if (!p) return go("");
  const recs = (await DB.recsOf(id)).sort((a, b) => a.created.localeCompare(b.created)), st = recs.filter(r => r.kind !== "word" && r.kind !== "consent"), w = new Set(recs.filter(r => r.kind === "word").map(r => r.word)).size;
  screen(p.name, "", el("p", { class: "tags" }, el("span", {}, `${T.shareIs}: ${T[p.share]}`), el("span", {}, p.code), p.village && el("span", { dir: "auto" }, p.village)),
    btn(T.recordStory, "mic", () => go("record-" + id), "main wide"), btn(`${T.recordWords} (${w}/100)`, "list", () => go("words-" + id), "wide"),
    st.length ? el("h2", {}, T.stories) : null,
    st.map(r => el("div", { class: "rec" }, el("div", {}, el("b", { dir: "auto" }, r.title || T.kinds[r.kind]), el("span", {}, `${T.kinds[r.kind]} · ${clock(r.samples / r.rate)}${r.recovered ? " *" : ""}`)),
      el("div", { class: "row" }, playButton(r, () => 0, () => r.samples / r.rate), btn(T.write, "pen", () => go("write-" + r.id), "quiet small"), el("button", { type: "button", class: "ib", "aria-label": T.del, onclick: async () => { if (await ask(T.delRec, T.del)) { await deleteRec(r.id); person(id); } } }, icon("trash"))))),
    el("nav", { class: "foot" }, recs.length ? btn(T.saveOne, "save", () => go("save-" + id)) : null, btn(T.delPerson, "trash", async () => { if (await ask(T.delPersonQ, T.del)) { await withdraw(p); go(""); } }, "quiet red")));
}
function recordScreen(id) {
  let kind = "story"; const title = el("input", { dir: "auto", placeholder: T.titleHint });
  const stage = el("div", { class: "stage" });
  const idle = () => stage.replaceChildren(btn(T.start, "mic", start, "main wide big"));
  async function start() {
    const time = el("b", { class: "time", role: "timer" }, "0:00"), bar = el("i"), hint = el("p", { class: "hint", role: "status" }, T.wait); let top = 0, at = 0, said = "";
    const r = new Recorder({ speaker: id, kind, title: title.value.trim() }, (peak, s) => {
      time.textContent = clock(s); bar.style.inlineSize = Math.min(100, Math.sqrt(peak) * 100) + "%"; top = Math.max(top, peak);
      if (++at % 40 === 0) { const say = top > 0.97 ? "loud" : top < 0.02 ? "wait" : top < 0.08 ? "quiet" : "good"; if (say !== said) { hint.textContent = T[say]; hint.className = "hint " + say; said = say; } top = 0; }
    });
    try { await r.start(); } catch (e) { return toast(micError(e), true); }
    live = r;
    const pause = btn(T.pause, null, () => { r.paused = !r.paused; pause.querySelector("span").textContent = r.paused ? T.resume : T.pause; stage.classList.toggle("paused", r.paused); }, "quiet");
    const end = async msg => { if (live !== r) return; live = null; stage.replaceChildren(note(T.saving)); r.rec.title = title.value.trim(); const done = await r.stop(); if (msg) toast(msg, true); done ? go("person-" + id) : idle(); };
    r.onLost = () => end(T.lostMic); r.onFail = () => end(T.full);
    stage.replaceChildren(time, el("div", { class: "meter", "aria-hidden": "true" }, bar), hint, btn(T.stop, "stop", () => end(), "rec wide big"), pause);
  }
  idle(); screen(T.recordStory, "person-" + id, field(T.title, title), el("h2", {}, T.kind), choice("kind", Object.entries(T.kinds), kind, v => { kind = v; if (live) live.rec.kind = v; }), stage);
}
async function wordsScreen(id) {
  const recs = {}; for (const r of await DB.recsOf(id)) if (r.kind === "word") recs[r.word] = r;
  const row = ([en, ur]) => {
    const box = el("div", { class: "word" });
    const draw = () => { const r = recs[en]; box.replaceChildren(...[el("div", {}, el("b", {}, ui === "ur" ? ur : en), el("span", { lang: ui === "ur" ? "en" : "ur" }, ui === "ur" ? en : ur)),
      el("div", { class: "row" }, r && playButton(r, () => 0, () => r.samples / r.rate), btn(r ? T.again : T.tap, "mic", start, r ? "quiet small" : "small")),
      r && el("input", { dir: "auto", value: r.text || "", placeholder: T.wordWrite, "aria-label": `${T.wordWrite}: ${en}`, onchange: e => { r.text = e.target.value.trim(); DB.put("recs", r); } })].filter(Boolean)); box.classList.toggle("done", !!r); };
    async function start() {
      if (live) return; const old = recs[en], r = new Recorder({ speaker: id, kind: "word", word: en, wordUr: ur, title: en, text: old?.text || "" });
      live = r; try { await r.start(); } catch (e) { live = null; return toast(micError(e), true); }
      const stop = btn(T.tapStop, "stop", async () => { live = null; const done = await r.stop(); if (done) { if (old) await deleteRec(old.id); recs[en] = done; } draw(); }, "rec small");
      box.querySelector(".row").replaceChildren(stop); stop.focus();
    }
    draw(); return box;
  };
  screen(T.words, "person-" + id, el("p", { class: "lead" }, T.wordsHow), WORDS.map(([en, ur, list]) => [el("h2", {}, ui === "ur" ? ur : en), el("div", { class: "words" }, list.map(row))]));
}
async function writeScreen(id) {
  const r = await DB.get("recs", id); if (!r) return go("");
  const back = "person-" + r.speaker, len = r.samples / r.rate; let target = null, k;
  if (!r.lines) { screen(T.write, back, note(T.cut)); r.lines = cutAtPauses(await loudness(r)); await DB.put("recs", r); if (location.hash !== "#write-" + id) return; }
  const keep = () => { clearTimeout(k); k = setTimeout(() => DB.put("recs", r), 400); };
  const list = el("ol", { class: "lines" });
  const area = (l, key, label) => el("textarea", { rows: 1, dir: "auto", value: l[key], placeholder: label, "aria-label": label, class: key === "t" ? "said" : "", onfocus: e => (target = e.target), oninput: e => { l[key] = e.target.value; e.target.style.height = "auto"; e.target.style.height = e.target.scrollHeight + 2 + "px"; keep(); } });
  const draw = () => list.replaceChildren(...r.lines.map((l, i) => el("li", {}, el("div", { class: "row" }, playButton(r, () => l.s, () => l.e), el("span", { class: "when" }, clock(l.s)),
    i < r.lines.length - 1 && el("button", { type: "button", class: "link", onclick: () => { const n = r.lines[i + 1]; r.lines.splice(i, 2, { s: l.s, e: n.e, t: [l.t, n.t].filter(Boolean).join(" "), m: [l.m, n.m].filter(Boolean).join(" ") }); keep(); draw(); } }, T.join)), area(l, "t", T.said), area(l, "m", T.means))));
  draw();
  const letters = (lang.letters || "").split(/\s+/).filter(Boolean);
  screen(r.title || T.write, back, el("p", { class: "lead" }, T.writeHow), playButton(r, () => 0, () => len, "wide"), r.lines.length ? list : note(T.empty),
    letters.length && r.lines.length ? el("div", { class: "letters", role: "toolbar", "aria-label": T.letters }, letters.map(c => el("button", { type: "button", onpointerdown: e => e.preventDefault(), onclick: () => { if (!target || !target.isConnected) return; target.setRangeText(c, target.selectionStart, target.selectionEnd, "end"); target.dispatchEvent(new Event("input")); target.focus(); } }, c))) : null);
}
async function saveScreen(id) {
  const people = (await DB.all("speakers")).filter(p => !id || p.id === id); let bytes = 0;
  for (const p of people) for (const r of await DB.recsOf(p.id)) bytes += (r.samples || 0) * 2;
  const out = el("div", { class: "stage" }), est = await navigator.storage?.estimate?.().catch(() => null);
  const run = async () => {
    const step = note(T.making); out.replaceChildren(step);
    try {
      const blob = await exportZip(people, lang, s => (step.textContent = `${T.making}: ${s}`)), name = `${slug(lang.name) || "stories"}-${id ? people[0].code + "-" : ""}${new Date().toISOString().slice(0, 10)}.zip`;
      if (await give(name, blob)) out.replaceChildren(note(`${T.saved}: ${name} (${mb(blob.size)})`, "ok"), btn(T.saveT, "save", run, "quiet")); else out.replaceChildren(note(T.saveNo, "bad"), btn(T.saveT, "save", run, "main wide"));
    } catch (e) { out.replaceChildren(note(e.message === "too big" ? T.tooBig : `${T.saveNo} ${e.message}`, "bad"), btn(T.saveT, "save", run, "quiet")); }
  };
  out.append(btn(T.saveT, "save", run, "main wide big"));
  screen(T.saveT, id ? "person-" + id : "", el("p", { class: "lead" }, T.saveHow), el("p", { class: "hint" }, `${T.size} ${mb(bytes)}`), out, est && est.quota ? el("p", { class: "hint" }, T.space(mb(est.usage), mb(est.quota - est.usage))) : null);
}
async function give(name, blob) {
  if (window.claude?.use) { const d = await claude.use("downloads"); if (d) { try { await d.save({ filename: name, data: blob }); return true; } catch { return false; } } }
  const a = el("a", { href: URL.createObjectURL(blob), download: name }); document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 60000); return true;
}
function settingsScreen() {
  const f = { name: el("input", { value: lang.name, dir: "auto" }), iso: el("input", { value: lang.iso, maxLength: 3, pattern: "[a-z]{3}" }), consent: el("textarea", { rows: 6, dir: "auto", value: lang.consent }), letters: el("input", { value: lang.letters, dir: "auto" }) };
  screen(T.settingsT, "", field(T.langName, f.name), field(T.iso, f.iso), field(T.myConsent, f.consent), field(T.lettersSet, f.letters),
    btn(T.save, "check", async () => { lang = Object.fromEntries(Object.entries(f).map(([k, x]) => [k, x.value.trim()])); await DB.set("lang", lang); go(""); }, "main wide"));
}
const helpScreen = () => screen(T.help, "", el("ol", { class: "tips" }, T.tips.map(t => el("li", {}, t))));

async function route() {
  T = TEXT[ui]; document.documentElement.lang = ui; document.documentElement.dir = ui === "ur" ? "rtl" : "ltr";
  if (live) { const r = live; live = null; await r.stop(); }                      // leaving a screen saves what was said
  const [a, id] = location.hash.slice(1).split("-");
  await ({ ask: askScreen, about: aboutScreen, person, record: recordScreen, words: wordsScreen, write: writeScreen, save: saveScreen, setup: settingsScreen, help: helpScreen }[a] || home)(id);
}
window.addEventListener("hashchange", route);
window.addEventListener("beforeunload", e => { if (live) { live.flush(); e.preventDefault(); } });
window.addEventListener("pagehide", () => live && live.flush());
window.addEventListener("unhandledrejection", e => toast(e.reason?.name === "QuotaExceededError" ? T.full : String(e.reason?.message || e.reason), true));

(async () => {
  try { await DB.open(); } catch { $("#main").textContent = "This browser does not let the page keep files. Open it in Chrome, not in a private window."; return; }
  ui = await DB.setting("ui", "en"); T = TEXT[ui];
  lang = await DB.setting("lang", { name: "Balti", iso: "bft", consent: "", letters: "ڃ ڇ ڗ ݜ کٔ نٚ ݨ ژ" });
  const saved = await recover();
  // Consent sound without a finished storyteller belongs to nobody, so it is not kept.
  const known = new Set((await DB.all("speakers")).map(p => p.id));
  for (const r of await DB.all("recs")) if (!known.has(r.speaker)) await deleteRec(r.id);
  await route(); const n = saved.filter(r => known.has(r.speaker)).length; if (n) toast(T.recovered(n));
  if ("serviceWorker" in navigator && window.top === window && document.querySelector('link[rel="manifest"]')) navigator.serviceWorker.register("sw.js").catch(() => {});
})();
