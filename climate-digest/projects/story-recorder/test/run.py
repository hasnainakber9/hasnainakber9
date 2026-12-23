"""Drive the built page in a real browser with a known sound as the microphone.

    python3 test/run.py [folder for screenshots]

The fake microphone plays three 440 Hz tones with pauses between them, so the test can check the
sound itself, and not only that a file exists.
"""
import asyncio, csv, functools, http.server, io, math, os, struct, sys, tempfile, threading, wave, zipfile
from playwright.async_api import async_playwright

HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.path.join(HERE, "..", "site")
SHOTS = sys.argv[1] if len(sys.argv) > 1 else None
PASS = []


def ok(name, cond, info=""):
    print(("ok   " if cond else "FAIL ") + name, info if not cond or info else ""); PASS.append(bool(cond))


def mic_file(path, rate=48000):
    """1.0 s quiet, then tones of 1.2, 0.8 and 1.6 s with 0.8 s pauses, then quiet: 8 s in all."""
    plan = [(0, 1.0), (1, 1.2), (0, .8), (1, .8), (0, .8), (1, 1.6), (0, 1.8)]; s = []
    for on, d in plan:
        for i in range(int(rate * d)): s.append(int((.4 * math.sin(2 * math.pi * 440 * i / rate) if on else .0006 * math.sin(i)) * 32767))
    with wave.open(path, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(struct.pack(f"<{len(s)}h", *s))


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


def pitch(data, rate):
    """Frequency from the number of upward zero crossings in the loud part."""
    n = [i for i in range(1, len(data)) if data[i - 1] < 0 <= data[i] and max(abs(v) for v in data[i:i + 40]) > 3000]
    gaps = sorted(b - a for a, b in zip(n, n[1:])); return rate / gaps[len(gaps) // 2] if gaps else 0


async def main():
    tmp = tempfile.mkdtemp(); mic = os.path.join(tmp, "mic.wav"); mic_file(mic)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=SITE)); threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_port}/"
    async with async_playwright() as p:
        ctx = await p.chromium.launch_persistent_context(os.path.join(tmp, "profile"), headless=True, executable_path=os.environ.get("CHROMIUM"), viewport={"width": 390, "height": 844}, device_scale_factor=2, accept_downloads=True, permissions=["microphone"],
            args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream", f"--use-file-for-fake-audio-capture={mic}", "--autoplay-policy=no-user-gesture-required"])
        page = ctx.pages[0]; errors = []
        page.on("pageerror", lambda e: errors.append(str(e))); page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        shot = lambda n: page.screenshot(path=os.path.join(SHOTS, n + ".png"), full_page=True) if SHOTS else asyncio.sleep(0)
        b = lambda t: page.get_by_role("button", name=t, exact=True)
        await page.goto(url); await page.wait_for_selector(".hero"); await shot("1-home-empty")

        async def person(name, share, named="Yes", child=False, spoken=True, village="Hushe"):
            await page.goto(url + "#"); await b("New storyteller").click(); await b("Next").click()
            ok(f"{name}: cannot go on without choices", "Ask first" in await page.inner_text("h1"))
            await page.get_by_text(share, exact=True).click()
            await page.locator(f"input[name=named][value={'y' if named == 'Yes' else 'n'}] + span").click()
            if child:
                await page.locator("input[name=child][value=y] + span").click()
            await b("Next").click(); ok(f"{name}: cannot go on without agreement", "Ask first" in await page.inner_text("h1"))
            if spoken: await b("Record the agreement").click(); await page.wait_for_timeout(1500); await b("Stop and save").click(); await page.get_by_text("Agreement recorded").wait_for()
            else: await b("They agreed, but not on a recording").click()
            if child:
                await b("Next").click(); ok(f"{name}: a child needs a guardian", "Ask first" in await page.inner_text("h1")); await page.get_by_label("Name of the parent").fill("Parent Test")
            if name == "Api Zainab": await shot("2-ask")
            await b("Next").click(); await page.get_by_label("Name", exact=True).fill(name) if named == "Yes" else await page.get_by_label("Name").first.fill(name)
            await page.get_by_label("Village").fill(village); await page.get_by_label("District").fill("Ghanche"); await page.get_by_label("Your name").fill("Volunteer One")
            if name == "Api Zainab": await shot("3-about")
            await b("Save").click(); await b("Record a story").wait_for()

        async def story(title, ms):
            await b("Record a story").click(); await page.get_by_label("What is it about?").fill(title); await b("Start recording").click(); await page.wait_for_timeout(ms)
            if title.startswith("The winter"): await shot("4-recording")
            await b("Stop and save").click(); await page.get_by_text(title).first.wait_for()

        await person("Api Zainab", "Everyone"); await story("The winter of the avalanche", 9500)
        size = await page.evaluate("DB.all('recs').then(r => r.filter(x => x.kind === 'story').map(x => x.samples / x.rate))")
        ok("a 9.5 s recording is about 9.5 s long", 9 < size[0] < 10.5, f"{size[0]:.2f} s"); await shot("5-person")

        # words
        await page.get_by_role("button", name="Record 100 words").click()
        first = page.locator(".word").first; await first.get_by_role("button", name="Record").click(); await page.wait_for_timeout(2500); await first.get_by_role("button", name="Stop").click()
        await first.get_by_role("button", name="Again").wait_for(); await first.locator("input").fill("چِک"); await first.locator("input").blur()
        ok("no stray words from the code", "undefined" not in await page.inner_text("main"))
        ok("100 words are listed", await page.locator(".word").count() == 100); await shot("6-words")

        # write
        await page.go_back(); await page.locator(".rec").first.get_by_role("button", name="Listen and write").click(); await page.locator(".lines li").first.wait_for()
        lines = await page.evaluate("DB.all('recs').then(r => r.find(x => x.kind === 'story').lines)")
        lengths = [round(l["e"] - l["s"], 1) for l in lines]; ok("cut at the pauses", 3 <= len(lines) <= 5, str(lengths))
        await page.locator(".said").first.fill("یلے کسل ”<b>&amp;“"); await page.locator(".lines li textarea").nth(1).fill("Once there was, =1+1")
        await page.locator(".said").nth(1).focus(); await page.locator(".letters button").first.click(); ok("letter bar writes into the line", await page.locator(".said").nth(1).input_value() == "ڃ")
        await page.locator(".lines li").first.get_by_role("button", name="Play").click(); await page.wait_for_timeout(200)
        ok("plays one line", await page.evaluate("!!sound")); await page.wait_for_timeout(600); await shot("7-write")

        # others: community, not named; family, child
        await person("Hidden Name", "Our community only", named="No", spoken=False, village="Tinyvillage"); await story("How to graft a glacier", 1500)
        await person("Small Child", "My family only", child=True); await story("=1+1 Lullaby", 1500)

        async def save():
            await page.goto(url + "#"); await b("Save everything to a file").click()
            async with page.expect_download() as d: await b("Save to a file").click()
            f = os.path.join(tmp, "out.zip"); await (await d.value).save_as(f); return zipfile.ZipFile(f)
        z = await save(); names = z.namelist(); ok("zip is whole", z.testzip() is None, f"{len(names)} files")
        opened = [n for n in names if n.startswith("1-")]; everything = b"".join(z.read(n) for n in opened)
        ok("open folder has the open story, sound and text", any(n.endswith(".wav") for n in opened) and any(n.endswith(".eaf") for n in opened) and any("words/" in n for n in opened))
        ok("private stories are not in the open folder", b"glacier" not in everything and b"Lullaby" not in everything)
        shared = b"".join(z.read(n) for n in names if n[0] in "12")
        ok("a hidden name and village are not in the shared folders", b"Hidden Name" not in shared and b"Tinyvillage" not in shared and "Hidden Name" not in "".join(names))
        ok("names and consent are in the private folder", b"Hidden Name" in z.read("private-consent/people.csv") and any("consent.wav" in n for n in names))
        wav = next(n for n in opened if n.endswith(".wav") and "words" not in n); w = wave.open(io.BytesIO(z.read(wav))); d = struct.unpack(f"<{w.getnframes()}h", w.readframes(w.getnframes()))
        ok("sound is 16-bit, one channel, 44.1 kHz or more", (w.getsampwidth(), w.getnchannels()) == (2, 1) and w.getframerate() >= 44100, str(w.getframerate()))
        hz = pitch(d, w.getframerate()); ok("the tone comes back at 440 Hz", abs(hz - 440) < 6, f"{hz:.1f} Hz")
        peak = max(map(abs, d)) / 32768; ok("loudness is not changed by the phone", .3 < peak < .5, f"peak {peak:.2f}, played 0.40")
        rows = list(csv.DictReader(io.StringIO(z.read("1-open-to-everyone/recordings.csv").decode("utf-8-sig")))); ok("table lists the recording", rows[0]["title"] == "The winter of the avalanche" and rows[0]["iso 639-3"] == "bft")
        e = z.read(next(n for n in opened if n.endswith(".eaf"))); open(os.path.join(tmp, "a.eaf"), "wb").write(e)
        try:
            import xmlschema; xs = os.path.join(HERE, "EAFv3.0.xsd"); xmlschema.validate(os.path.join(tmp, "a.eaf"), xs); ok("ELAN file fits the official EAF 3.0 schema", True)
        except ImportError: print("skip ELAN schema: pip install xmlschema")
        except Exception as x: ok("ELAN file fits the official EAF 3.0 schema", False, str(x)[:400])
        import xml.etree.ElementTree as E; val = [a.text for a in E.fromstring(e).iter("ANNOTATION_VALUE")]; ok("text comes back exactly", val[0] == "یلے کسل ”<b>&amp;“", str(val))
        ok("booklet shows typed text as text", b"<b>&" not in z.read("1-open-to-everyone/booklet.html"))
        ok("a title that looks like a formula stays text", b",'=1+1 Lullaby," in z.read("3-family-only/recordings.csv"))

        # phone dies in the middle
        await page.goto(url + "#"); await page.locator(".card", has_text="Api Zainab").click(); await b("Record a story").click(); await page.get_by_label("What is it about?").fill("Cut off"); await b("Start recording").click(); await page.wait_for_timeout(9500)
        p2 = await ctx.new_page(); cdp = await ctx.new_cdp_session(page); await page.evaluate("window.onbeforeunload=null")
        try: await asyncio.wait_for(cdp.send("Page.crash"), 3)
        except Exception: pass
        page = p2; page.on("pageerror", lambda e: errors.append(str(e))); await page.goto(url); await page.wait_for_selector(".hero"); await page.wait_for_timeout(500)
        r = await page.evaluate("DB.all('recs').then(r => r.filter(x => x.recovered).map(x => [x.samples / x.rate, x.chunks]))"); ok("after a crash the story is kept up to the last seconds", r and r[0][0] >= 7.5, str(r))

        # withdraw
        await page.locator(".card", has_text="Hidden Name").click(); await b("Delete this person and all recordings").click(); await page.locator("dialog .danger").click(); await page.wait_for_selector(".hero"); await page.wait_for_timeout(300)
        left = await page.evaluate("Promise.all([DB.all('speakers'),DB.all('recs'),DB.all('chunks')]).then(([s,r,c])=>[s.length,r.filter(x=>!s.some(y=>y.id===x.speaker)).length,c.filter(x=>!r.some(y=>y.id===x.rec)).length])"); ok("a withdrawal leaves nothing behind", left == [2, 0, 0], str(left))
        z = await save(); allb = b"".join(z.read(n) for n in z.namelist()); ok("the log has a date and a code, no name", b"Hidden Name" not in allb and b"bft002" in z.read("private-consent/deleted.csv"))

        # Urdu, right to left
        await page.goto(url + "#"); await page.get_by_role("button", name="اردو").click(); await page.wait_for_timeout(300); ok("Urdu turns the page right to left", await page.evaluate("document.documentElement.dir") == "rtl")
        await shot("8-home-urdu"); await page.goto(url + "#ask"); await page.wait_for_timeout(300); await shot("9-ask-urdu"); wide = await page.evaluate("document.documentElement.scrollWidth - innerWidth"); ok("nothing runs off a phone screen", wide <= 0, str(wide))
        await page.goto(url + "#words-" + (await page.evaluate("DB.all('speakers').then(s=>s[0].id)"))); await page.wait_for_timeout(300); await shot("10-words-urdu")
        missing = await page.evaluate("Object.keys(TEXT.en).filter(k => !(k in TEXT.ur)).concat(Object.keys(TEXT.ur).filter(k => !(k in TEXT.en)))"); ok("every sentence exists in both languages", missing == [], str(missing))

        # no signal
        await page.goto(url); await page.evaluate("navigator.serviceWorker.ready.then(() => 1)"); srv.shutdown(); srv.server_close()
        await page.reload(); await page.wait_for_selector(".hero"); ok("opens with no connection at all", await page.locator(".card").count() == 2)
        await page.locator(".card").first.click(); await page.wait_for_timeout(200); await page.locator(".b.main").first.click(); await page.wait_for_timeout(200); await page.locator(".stage .b").first.click(); await page.wait_for_timeout(1500); await page.locator(".stage .rec").click(); await page.wait_for_timeout(500)
        ok("records with no connection", await page.locator("div.rec").count() >= 1)
        bad = [e for e in errors if "ERR_" not in e and "Failed to load" not in e]; ok("no errors in the page", not bad, str(bad[:3]))
        await ctx.close()
    print(f"{sum(PASS)} of {len(PASS)} checks passed"); sys.exit(0 if all(PASS) else 1)


asyncio.run(main())
