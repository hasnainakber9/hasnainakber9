// Storage, sound and export. No page code here, so the tests can call these directly.

// ---------- small helpers
const enc = new TextEncoder();
const uid = () => Date.now().toString(36) + Math.floor(Math.random() * 46656).toString(36).padStart(3, "0");
const pad = (n, w = 2) => String(n).padStart(w, "0");
const clock = s => (s >= 3600 ? Math.floor(s / 3600) + ":" + pad(Math.floor(s / 60) % 60) : Math.floor(s / 60)) + ":" + pad(Math.floor(s) % 60);
const xml = s => String(s ?? "").replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g, "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
const csvCell = v => { v = String(v ?? ""); if (/^[=+\-@\t\r]/.test(v)) v = "'" + v; return /[",\n\r]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; };
const csv = rows => "\ufeff" + rows.map(r => r.map(csvCell).join(",")).join("\r\n") + "\r\n";
const slug = s => String(s || "").normalize("NFKD").replace(/[^A-Za-z0-9]+/g, "-").replace(/^-+|-+$/g, "").toLowerCase().slice(0, 40);

// ---------- database: everything stays in this browser on this phone
const DB = {
  db: null,
  open() {
    return new Promise((ok, no) => {
      const q = indexedDB.open("story-recorder", 1);
      q.onupgradeneeded = () => {
        const d = q.result;
        d.createObjectStore("speakers", { keyPath: "id" });
        d.createObjectStore("recs", { keyPath: "id" }).createIndex("speaker", "speaker");
        d.createObjectStore("chunks", { keyPath: ["rec", "n"] });
        d.createObjectStore("log", { keyPath: "id" });
        d.createObjectStore("settings", { keyPath: "k" });
      };
      q.onsuccess = () => { DB.db = q.result; ok(); };
      q.onerror = () => no(q.error);
    });
  },
  tx(store, mode, fn) {
    return new Promise((ok, no) => {
      const t = DB.db.transaction(store, mode), r = fn(t.objectStore(store));
      t.oncomplete = () => ok(r && "result" in r ? r.result : undefined);
      t.onerror = t.onabort = () => no(t.error || new Error("storage"));
    });
  },
  get: (s, k) => DB.tx(s, "readonly", o => o.get(k)),
  all: s => DB.tx(s, "readonly", o => o.getAll()),
  put: (s, v) => DB.tx(s, "readwrite", o => o.put(v)),
  del: (s, k) => DB.tx(s, "readwrite", o => o.delete(k)),
  recsOf: id => DB.tx("recs", "readonly", o => o.index("speaker").getAll(id)),
  chunk: (rec, n) => DB.tx("chunks", "readonly", o => o.get([rec, n])),
  chunkCount: rec => DB.tx("chunks", "readonly", o => o.count(IDBKeyRange.bound([rec, 0], [rec, 1e9]))),
  dropChunks: rec => DB.tx("chunks", "readwrite", o => o.delete(IDBKeyRange.bound([rec, 0], [rec, 1e9]))),
  async setting(k, d) { const r = await DB.get("settings", k); return r ? r.v : d; },
  set: (k, v) => DB.put("settings", { k, v }),
};

async function deleteRec(id) { await DB.dropChunks(id); await DB.del("recs", id); }

// Take back everything one person gave. The log keeps the date and the code, never the name.
async function withdraw(speaker) {
  const recs = await DB.recsOf(speaker.id);
  for (const r of recs) await deleteRec(r.id);
  await DB.del("speakers", speaker.id);
  await DB.put("log", { id: uid(), at: new Date().toISOString(), code: speaker.code, what: `deleted ${recs.length} recordings at the speaker's request` });
}

// A phone can die in the middle of a story. Sound is saved every few seconds, so on the next
// start any recording that was never closed is closed with what was saved.
async function recover() {
  const out = [];
  for (const r of await DB.all("recs")) {
    if (r.done) continue;
    const n = await DB.chunkCount(r.id);
    if (!n) { await DB.del("recs", r.id); continue; }
    let samples = 0;
    for (let i = 0; i < n; i++) { const c = await DB.chunk(r.id, i); samples += c.data.byteLength / 2; }
    Object.assign(r, { done: true, recovered: true, chunks: n, samples });
    await DB.put("recs", r); out.push(r);
  }
  return out;
}

// ---------- recording: plain sound, no phone "improvements", 16-bit, one channel
const CHUNK_SECONDS = 4;
const WORKLET = `registerProcessor("tap",class extends AudioWorkletProcessor{constructor(){super();this.b=new Float32Array(2048);this.i=0}process(x){const c=x[0][0];if(c)for(let k=0;k<c.length;k++){this.b[this.i++]=c[k];if(this.i===2048){this.port.postMessage(this.b.slice());this.i=0}}return true}})`;

class Recorder {
  constructor(meta, onLevel) { this.meta = meta; this.onLevel = onLevel; this.paused = false; this.buf = []; this.have = 0; this.n = 0; this.samples = 0; this.queue = Promise.resolve(); this.failed = null; }
  async start() {
    this.stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: false, noiseSuppression: false, autoGainControl: false } });
    this.ctx = new (window.AudioContext || window.webkitAudioContext)();
    await this.ctx.resume();
    this.rate = Math.round(this.ctx.sampleRate);
    this.rec = Object.assign({ id: uid(), rate: this.rate, created: new Date().toISOString(), done: false, chunks: 0, samples: 0, lines: null }, this.meta);
    await DB.put("recs", this.rec);
    const src = this.ctx.createMediaStreamSource(this.stream), mute = this.ctx.createGain();
    mute.gain.value = 0;
    try {
      const url = URL.createObjectURL(new Blob([WORKLET], { type: "text/javascript" }));
      await this.ctx.audioWorklet.addModule(url); URL.revokeObjectURL(url);
      this.node = new AudioWorkletNode(this.ctx, "tap");
      this.node.port.onmessage = e => this.take(e.data);
    } catch {
      this.node = this.ctx.createScriptProcessor(2048, 1, 1);
      this.node.onaudioprocess = e => this.take(e.inputBuffer.getChannelData(0).slice());
    }
    src.connect(this.node); this.node.connect(mute); mute.connect(this.ctx.destination);
    // The phone can take the microphone away, for example for a call.
    this.stream.getAudioTracks()[0].onended = () => { this.lost = true; this.onLost && this.onLost(); };
    try { this.lock = await navigator.wakeLock?.request("screen"); } catch { /* not every phone allows it */ }
    this.relock = async () => { if (document.visibilityState === "visible" && !this.stopped) { try { this.lock = await navigator.wakeLock?.request("screen"); } catch { /* same */ } if (this.ctx.state === "suspended") this.ctx.resume(); } };
    document.addEventListener("visibilitychange", this.relock);
    return this.rec;
  }
  take(f) {
    let peak = 0;
    for (let i = 0; i < f.length; i++) { const a = Math.abs(f[i]); if (a > peak) peak = a; }
    this.onLevel && this.onLevel(peak, this.samples / this.rate);
    if (this.paused || this.stopped) return;
    const s = new Int16Array(f.length);
    for (let i = 0; i < f.length; i++) { const v = Math.max(-1, Math.min(1, f[i])); s[i] = v < 0 ? v * 32768 : v * 32767; }
    this.buf.push(s); this.have += s.length; this.samples += s.length;
    if (this.have >= this.rate * CHUNK_SECONDS) this.flush();
  }
  flush() {
    if (!this.have) return;
    const all = new Int16Array(this.have); let o = 0;
    for (const b of this.buf) { all.set(b, o); o += b.length; }
    this.buf = []; this.have = 0;
    const row = { rec: this.rec.id, n: this.n++, data: all.buffer };
    this.queue = this.queue.then(() => DB.put("chunks", row)).catch(e => { this.failed = e; this.onFail && this.onFail(e); });
  }
  async stop() {
    this.stopped = true; this.flush();
    document.removeEventListener("visibilitychange", this.relock);
    this.stream.getTracks().forEach(t => t.stop());
    try { this.node.disconnect(); await this.ctx.close(); await this.lock?.release(); } catch { /* already closed */ }
    await this.queue;
    Object.assign(this.rec, { done: true, chunks: this.n, samples: this.samples });
    if (!this.samples) { await DB.del("recs", this.rec.id); return null; }
    await DB.put("recs", this.rec);
    return this.rec;
  }
}

// ---------- reading sound back
function wavHeader(samples, rate) {
  const b = new ArrayBuffer(44), v = new DataView(b), bytes = samples * 2;
  const s = (o, t) => { for (let i = 0; i < t.length; i++) v.setUint8(o + i, t.charCodeAt(i)); };
  s(0, "RIFF"); v.setUint32(4, 36 + bytes, true); s(8, "WAVEfmt "); v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true);
  v.setUint32(24, rate, true); v.setUint32(28, rate * 2, true); v.setUint16(32, 2, true); v.setUint16(34, 16, true); s(36, "data"); v.setUint32(40, bytes, true);
  return b;
}
async function* pcm(rec) { for (let i = 0; i < rec.chunks; i++) { const c = await DB.chunk(rec.id, i); yield new Int16Array(c.data); } }

async function samplesBetween(rec, from, to) {
  const a = Math.max(0, Math.floor(from * rec.rate)), b = Math.min(rec.samples, Math.ceil(to * rec.rate)), out = new Int16Array(Math.max(0, b - a));
  let at = 0;
  for await (const c of pcm(rec)) {
    if (at + c.length > a && at < b) { const s = Math.max(a, at), e = Math.min(b, at + c.length); out.set(c.subarray(s - at, e - at), s - a); }
    at += c.length; if (at >= b) break;
  }
  return out;
}

// Loudness every 30 ms, used for the picture of the sound and for finding pauses.
async function loudness(rec, step = 0.03) {
  const w = Math.round(rec.rate * step), out = []; let sum = 0, k = 0;
  for await (const c of pcm(rec)) for (let i = 0; i < c.length; i++) { sum += c[i] * c[i]; if (++k === w) { out.push(Math.sqrt(sum / w) / 32768); sum = 0; k = 0; } }
  if (k > w / 2) out.push(Math.sqrt(sum / k) / 32768);
  return out;
}

// Cut a story into lines at the pauses. The limit is set from the quiet parts of this
// recording, so a noisy kitchen and a quiet room both work.
function cutAtPauses(level, step = 0.03, pause = 0.45, longest = 14) {
  if (!level.length) return [];
  const sorted = [...level].sort((a, b) => a - b), quiet = sorted[Math.floor(sorted.length * 0.1)], loud = sorted[Math.floor(sorted.length * 0.95)];
  const limit = Math.max(0.0015, Math.min(quiet * 2.5, quiet + (loud - quiet) * 0.2));
  const need = Math.round(pause / step), parts = []; let start = -1, still = 0;
  level.forEach((v, i) => {
    if (v > limit) { if (start < 0) start = i; still = 0; }
    else if (start >= 0 && ++still >= need) { parts.push([start, i - still + 1]); start = -1; still = 0; }
  });
  if (start >= 0) parts.push([start, level.length - still]);
  const out = [];
  for (let [a, b] of parts) {
    if ((b - a) * step < 0.2) continue;                                  // a knock or a cough
    while ((b - a) * step > longest) {                                   // no pause for a long time: cut at the quietest moment
      const lo = a + Math.round(longest * 0.5 / step), hi = a + Math.round(longest / step); let q = lo;
      for (let i = lo; i < hi; i++) if (level[i] < level[q]) q = i;
      out.push([a, q]); a = q;
    }
    out.push([a, b]);
  }
  const end = level.length * step;
  return out.map(([a, b]) => ({ s: +Math.max(0, a * step - 0.1).toFixed(2), e: +Math.min(end, b * step + 0.1).toFixed(2), t: "", m: "" }))
    .map((l, i, all) => (i && l.s < all[i - 1].e ? { ...l, s: +((l.s + all[i - 1].e) / 2).toFixed(2) } : l))
    .map((l, i, all) => (all[i + 1] && l.e > all[i + 1].s ? { ...l, e: all[i + 1].s } : l));
}

// ---------- text files for archives and for reading
function eaf(rec, sp, lang, file) {
  const tier = lang.name || "Text", slots = [], main = [], tr = []; let id = 0;
  (rec.lines || []).filter(l => l.t.trim() || l.m.trim()).forEach(l => {
    const a = "ts" + (slots.length + 1), b = "ts" + (slots.length + 2);
    slots.push(`<TIME_SLOT TIME_SLOT_ID="${a}" TIME_VALUE="${Math.round(l.s * 1000)}"/>`, `<TIME_SLOT TIME_SLOT_ID="${b}" TIME_VALUE="${Math.round(l.e * 1000)}"/>`);
    const me = "a" + ++id;
    main.push(`<ANNOTATION><ALIGNABLE_ANNOTATION ANNOTATION_ID="${me}" TIME_SLOT_REF1="${a}" TIME_SLOT_REF2="${b}"><ANNOTATION_VALUE>${xml(l.t)}</ANNOTATION_VALUE></ALIGNABLE_ANNOTATION></ANNOTATION>`);
    if (l.m.trim()) tr.push(`<ANNOTATION><REF_ANNOTATION ANNOTATION_ID="a${++id}" ANNOTATION_REF="${me}"><ANNOTATION_VALUE>${xml(l.m)}</ANNOTATION_VALUE></REF_ANNOTATION></ANNOTATION>`);
  });
  const who = xml(sp.showName ? sp.name : sp.code);
  return `<?xml version="1.0" encoding="UTF-8"?>
<ANNOTATION_DOCUMENT AUTHOR="${xml(sp.recordist)}" DATE="${rec.created.slice(0, 19)}+00:00" FORMAT="3.0" VERSION="3.0" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="http://www.mpi.nl/tools/elan/EAFv3.0.xsd">
<HEADER MEDIA_FILE="" TIME_UNITS="milliseconds"><MEDIA_DESCRIPTOR MEDIA_URL="${xml(file)}" MIME_TYPE="audio/x-wav" RELATIVE_MEDIA_URL="./${xml(file)}"/><PROPERTY NAME="lastUsedAnnotationId">${id}</PROPERTY></HEADER>
<TIME_ORDER>${slots.join("")}</TIME_ORDER>
<TIER LINGUISTIC_TYPE_REF="text" PARTICIPANT="${who}" TIER_ID="${xml(tier)}">${main.join("")}</TIER>
<TIER LINGUISTIC_TYPE_REF="meaning" PARENT_REF="${xml(tier)}" PARTICIPANT="${who}" TIER_ID="Meaning">${tr.join("")}</TIER>
<LINGUISTIC_TYPE GRAPHIC_REFERENCES="false" LINGUISTIC_TYPE_ID="text" TIME_ALIGNABLE="true"/>
<LINGUISTIC_TYPE CONSTRAINTS="Symbolic_Association" GRAPHIC_REFERENCES="false" LINGUISTIC_TYPE_ID="meaning" TIME_ALIGNABLE="false"/>
<CONSTRAINT DESCRIPTION="1-1 association with a parent annotation" STEREOTYPE="Symbolic_Association"/>
</ANNOTATION_DOCUMENT>
`;
}
// In a small village "an old woman from Hushe" is already a name. If the speaker does not
// want to be named, the shared files give the district only.
const place = sp => (sp.showName ? [sp.village, sp.district].filter(Boolean).join(", ") : sp.district || "");
const stamp = s => { const ms = Math.round(s * 1000); return `${pad(Math.floor(ms / 3600000))}:${pad(Math.floor(ms / 60000) % 60)}:${pad(Math.floor(ms / 1000) % 60)},${pad(ms % 1000, 3)}`; };
const srt = rec => (rec.lines || []).filter(l => l.t.trim() || l.m.trim()).map((l, i) => `${i + 1}\n${stamp(l.s)} --> ${stamp(l.e)}\n${[l.t, l.m].map(x => x.trim()).filter(Boolean).join("\n")}\n`).join("\n");

function booklet(items, lang) {
  const line = l => `<p class="t" dir="auto">${xml(l.t)}</p>${l.m.trim() ? `<p class="m" dir="auto">${xml(l.m)}</p>` : ""}`;
  return `<!doctype html><html lang="${xml(lang.iso || "und")}"><meta charset="utf-8"><title>${xml(lang.name)} stories</title><style>
@page{size:A5;margin:16mm}body{font:12pt/1.5 Georgia,serif;max-width:120mm;margin:auto;color:#111}section{break-before:page}section:first-of-type{break-before:auto}
h1{font-size:20pt;margin:0 0 2mm;line-height:1.9}.by{color:#555;margin:0 0 8mm}.t{font:15pt/2.1 "Noto Nastaliq Urdu","Jameel Noori Nastaleeq","Noto Naskh Arabic",Georgia,serif;margin:3mm 0 0}.m{color:#444;font-size:10.5pt;margin:0 0 3mm}</style>
${items.map(({ rec, sp, file }) => `<section><h1 dir="auto">${xml(rec.title || "Story")}</h1><p class="by">${[sp.showName && sp.name, place(sp)].filter(Boolean).map(xml).join(", ")}. Sound: ${xml(file)}</p>${rec.lines.filter(l => l.t.trim()).map(line).join("")}</section>`).join("\n")}</html>`;
}

// ---------- zip: files are only stored, not squeezed, so sound of any length goes through piece by piece
const CRC = (() => { const t = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
class Zip {
  constructor() { this.parts = []; this.dir = []; this.at = 0; const d = new Date(); this.time = (d.getHours() << 11) | (d.getMinutes() << 5) | (d.getSeconds() >> 1); this.date = ((d.getFullYear() - 1980) << 9) | ((d.getMonth() + 1) << 5) | d.getDate(); }
  async add(name, pieces) {
    let crc = 0xffffffff, size = 0; const body = [];
    for await (const p of pieces) {
      const u = typeof p === "string" ? enc.encode(p) : p instanceof ArrayBuffer ? new Uint8Array(p) : new Uint8Array(p.buffer, p.byteOffset, p.byteLength);
      for (let i = 0; i < u.length; i++) crc = CRC[(crc ^ u[i]) & 255] ^ (crc >>> 8);
      size += u.length; body.push(new Blob([u]));
    }
    crc = (crc ^ 0xffffffff) >>> 0;
    const n = enc.encode(name), h = new DataView(new ArrayBuffer(30));
    [[0, 0x04034b50, 4], [4, 20, 2], [6, 0x0800, 2], [8, 0, 2], [10, this.time, 2], [12, this.date, 2], [14, crc, 4], [18, size, 4], [22, size, 4], [26, n.length, 2], [28, 0, 2]].forEach(([o, v, w]) => (w === 4 ? h.setUint32(o, v, true) : h.setUint16(o, v, true)));
    this.parts.push(h.buffer, n, ...body); this.dir.push({ n, crc, size, at: this.at }); this.at += 30 + n.length + size;
    if (this.at > 0xffffffff) throw new Error("too big");
  }
  blob() {
    const start = this.at; let len = 0; const parts = [...this.parts];
    for (const f of this.dir) {
      const h = new DataView(new ArrayBuffer(46));
      [[0, 0x02014b50, 4], [4, 20, 2], [6, 20, 2], [8, 0x0800, 2], [10, 0, 2], [12, this.time, 2], [14, this.date, 2], [16, f.crc, 4], [20, f.size, 4], [24, f.size, 4], [28, f.n.length, 2], [42, f.at, 4]].forEach(([o, v, w]) => (w === 4 ? h.setUint32(o, v, true) : h.setUint16(o, v, true)));
      parts.push(h.buffer, f.n); len += 46 + f.n.length;
    }
    const e = new DataView(new ArrayBuffer(22));
    e.setUint32(0, 0x06054b50, true); e.setUint16(8, this.dir.length, true); e.setUint16(10, this.dir.length, true); e.setUint32(12, len, true); e.setUint32(16, start, true);
    return new Blob([...parts, e.buffer], { type: "application/zip" });
  }
}

const FOLDER = { open: "1-open-to-everyone", community: "2-community-only", family: "3-family-only" };
const wavPieces = async function* (rec) { yield wavHeader(rec.samples, rec.rate); yield* pcm(rec); };

// One zip. Each person's choice decides the folder, so a private story is never next to an open one.
async function exportZip(speakers, lang, onStep = () => {}) {
  const zip = new Zip(), byShare = { open: [], community: [], family: [] }, words = { open: [], community: [], family: [] };
  const people = [["code", "name", "name may be shown", "who may hear", "age group", "gender", "village", "district", "other languages", "recorded by", "consent", "consent date", "adult who agreed (for a child)"]];
  for (const sp of speakers) {
    const recs = (await DB.recsOf(sp.id)).filter(r => r.done).sort((a, b) => a.created.localeCompare(b.created));
    const dir = FOLDER[sp.share]; let story = 0;
    people.push([sp.code, sp.name, sp.showName ? "yes" : "no", sp.share, sp.age, sp.gender, sp.village, sp.district, sp.langs, sp.recordist, sp.consentHow, sp.consentAt, sp.guardian]);
    for (const r of recs) {
      onStep(sp.code + (r.title ? " · " + r.title : ""));
      if (r.kind === "consent") { await zip.add(`private-consent/${sp.code}-consent.wav`, wavPieces(r)); continue; }
      const base = r.kind === "word" ? `${sp.code}-word-${slug(r.word)}` : `${sp.code}-${pad(++story)}${slug(r.title) ? "-" + slug(r.title) : ""}`, file = base + ".wav";
      if (r.kind === "word") {
        await zip.add(`${dir}/words/${file}`, wavPieces(r));
        words[sp.share].push([sp.code, r.word, r.wordUr, r.text || "", (r.samples / r.rate).toFixed(2), file]); continue;
      }
      await zip.add(`${dir}/${file}`, wavPieces(r));
      const has = (r.lines || []).some(l => l.t.trim() || l.m.trim());
      if (has) { await zip.add(`${dir}/${base}.eaf`, [eaf(r, sp, lang, file)]); await zip.add(`${dir}/${base}.srt`, [srt(r)]); }
      byShare[sp.share].push({ rec: r, sp, file, has });
    }
  }
  for (const k of Object.keys(FOLDER)) {
    if (byShare[k].length) {
      await zip.add(`${FOLDER[k]}/recordings.csv`, [csv([["file", "speaker", "title", "kind", "language", "iso 639-3", "village", "district", "date", "seconds", "sample rate", "written down", "note"],
        ...byShare[k].map(({ rec: r, sp, file, has }) => [file, sp.showName ? sp.name : sp.code, r.title, r.kind, lang.name, lang.iso, sp.showName ? sp.village : "", sp.district, r.created.slice(0, 10), (r.samples / r.rate).toFixed(1), r.rate, has ? "yes" : "no", r.recovered ? "phone stopped before the end" : ""])])]);
      const told = byShare[k].filter(x => (x.rec.lines || []).some(l => l.t.trim()));
      if (told.length) await zip.add(`${FOLDER[k]}/booklet.html`, [booklet(told, lang)]);
    }
    if (words[k].length) await zip.add(`${FOLDER[k]}/words/words.csv`, [csv([["speaker", "english", "urdu", "word as written", "seconds", "file"], ...words[k]])]);
  }
  await zip.add("private-consent/people.csv", [csv(people)]);
  const log = await DB.all("log");
  if (log.length) await zip.add("private-consent/deleted.csv", [csv([["date", "code", "what"], ...log.map(l => [l.at, l.code, l.what])])]);
  await zip.add("READ-ME.txt", [`${lang.name} recordings, saved ${new Date().toISOString().slice(0, 10)}\r\n\r\n` +
    `${FOLDER.open}: may be shared with anyone.\r\n${FOLDER.community}: only for people of the community.\r\n${FOLDER.family}: only for the speaker's family.\r\nprivate-consent: names and spoken agreements. Do not share this folder.\r\n\r\n` +
    `.wav is the sound. .eaf opens in ELAN (archive.mpi.nl/tla/elan). .srt is subtitles. .csv opens in any spreadsheet. booklet.html can be printed on A5 paper.\r\n`]);
  return zip.blob();
}
