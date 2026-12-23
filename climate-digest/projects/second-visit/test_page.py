"""Clicks through the page in a browser. python3 test_page.py [folder for pictures]"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
OUT, n = sys.argv[1] if len(sys.argv) > 1 else None, 0


def ok(what, cond):
    global n; n += bool(cond); print("ok  " if cond else "FAIL", what); assert cond, what


with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/opt/pw-browsers/chromium"); c = b.new_context(viewport={"width": 1280, "height": 900}, offline=False); g = c.new_page(); err = []; g.on("pageerror", lambda e: err.append(str(e)))
    g.route("**/fonts.g*/**", lambda r: r.abort()); g.goto("file://" + str(Path("page/index.html").resolve())); shot = lambda f: OUT and g.screenshot(path=f"{OUT}/{f}.png", full_page=True)  # noqa: E731
    ok("opens in round 7 with 4 places", "Round 7" in g.inner_text("#roundh") and g.locator("#list li").count() == 4); ok("24 places visited", g.locator("#seen tbody tr").count() == 24); shot("desk")
    g.click("#next"); ok("asks for missing numbers", "Type the damaged homes" in g.inner_text("#say"))
    for r in range(3): g.click("#fill"); g.click("#next"); g.wait_for_timeout(120)
    ok("round 10 after three rounds", "Round 10" in g.inner_text("#roundh")); s = g.inner_text("#score"); print("    ", s.replace("\n", " ")); ok("score is shown", "36 of 172" in s)
    before = g.inner_text("#list"); g.click("#fill"); g.click("#next"); g.wait_for_timeout(120); g.click("#undo"); g.wait_for_timeout(120); ok("undo brings the round back with its numbers", "Round 10" in g.inner_text("#roundh") and g.locator("#list input").first.input_value() != "" and g.inner_text("#list") == before)
    g.locator("#list .na").first.click(); ok("no access switches the field off", g.locator("#list input").first.is_disabled()); shot("late")
    g.reload(); ok("a reload keeps the work", "Round 10" in g.inner_text("#roundh") and g.locator("#list input").first.is_disabled())
    g.click("#lang"); ok("Urdu, right to left", g.evaluate("document.documentElement.dir") == "rtl" and "اگلا دورہ" in g.inner_text("h1")); shot("ur"); g.click("#lang")
    g.select_option("#pick", "st-louis"); g.wait_for_timeout(150); s = g.inner_text("#score"); print("    ", s.replace("\n", " ")); ok("St. Louis opens with 10 visits", "10 of 74" in s)
    for r in range(3): g.click("#fill"); g.click("#next"); g.wait_for_timeout(100)
    print("    ", g.inner_text("#score").replace("\n", " ")); shot("stl"); ok("St. Louis goes on", "16 of 74" in g.inner_text("#score"))
    g.click("#open"); g.fill("#csv", 'Name;District;Latitude;Longitude;Population;Damaged\n"A; <b>x</b>";D;30.1;71.1;4,200;\nB;D;30.12;71.1;1800;90\nC;D;30.2;71.3;900;\nD;E;33.0;73.0;1000;\nbad;E;;73;5;\n'); g.click("#use"); g.wait_for_timeout(150)
    ok("own list: 4 places in, 1 line out", "4 places loaded. 1 lines left out" in g.inner_text("#loadsay")); ok("own list: visited place is not proposed again, near ones first", g.locator("#list li").count() == 3 and "A; <b>x</b>" in g.locator("#list li").first.inner_text())
    ok("own list: practice buttons are gone", g.locator("#fill").is_hidden() and g.locator("#score").is_hidden())
    g.locator("#list input").nth(0).fill("10"); g.locator("#list input").nth(1).fill("0"); g.locator("#list input").nth(2).fill("3"); g.click("#next"); g.wait_for_timeout(120); ok("list finished", "Every place" in g.inner_text("#roundh"))
    g.fill("#csv", "hello"); g.click("#use"); ok("bad table is explained", "No places found" in g.inner_text("#loadsay")); g.click("#demo"); g.wait_for_timeout(150); ok("back to practice, round 1 by people", "Round 1" in g.inner_text("#roundh") and "most people" in g.inner_text("#roundp"))
    for w in (360, 720): g.set_viewport_size({"width": w, "height": 800}); g.wait_for_timeout(100); ok(f"no sideways scroll at {w}", g.evaluate("document.documentElement.scrollWidth<=innerWidth")); shot(f"w{w}")
    g.click("#lang"); g.set_viewport_size({"width": 360, "height": 800}); ok("no sideways scroll in Urdu at 360", g.evaluate("document.documentElement.scrollWidth<=innerWidth")); g.click("#lang")
    g.emulate_media(color_scheme="dark"); g.set_viewport_size({"width": 1280, "height": 900}); shot("dark"); ok("no errors on the page", not err); print(n, "checks passed"); b.close()
