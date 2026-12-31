"""
Smoke tests for nodriver against the installed Chrome.

  python tests/smoke.py --out results/latest.json [--channel stable|beta]

Set CHROME_PATH to test a specific Chrome binary (for example /usr/bin/google-chrome-beta).

Starts a local test page, then checks: launch, navigate, select, evaluate,
screenshot, cookies and headless mode. Writes a JSON result and exits with
code 1 if any check fails. Standard library only, besides nodriver.
"""
import argparse
import asyncio
import datetime as dt
import http.server
import importlib.metadata as md
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import nodriver as uc

# GitHub-hosted Ubuntu runners block Chrome's sandbox, so turn it off there.
SANDBOX = not (os.environ.get("GITHUB_ACTIONS") == "true" or (hasattr(os, "geteuid") and os.geteuid() == 0))

PAGE = b"""<!doctype html><html><head><title>Compat test page</title></head><body>
<h1 id="heading">Hello nodriver</h1>
<ul><li class="item">one</li><li class="item">two</li><li class="item">three</li></ul>
<script>document.cookie = "compat=ok; path=/";</script>
</body></html>"""


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(PAGE)

    def log_message(self, *args):
        pass


def chrome_version():
    candidates = [
        os.environ.get("CHROME_PATH"),
        "google-chrome",
        "google-chrome-stable",
        "chromium",
        "chromium-browser",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    ]
    for c in candidates:
        if not c:
            continue
        path = c if os.path.exists(c) else shutil.which(c)
        if path:
            try:
                out = subprocess.run([path, "--version"], capture_output=True, text=True, timeout=20).stdout.strip()
                if out:
                    return out
            except (OSError, subprocess.SubprocessError):
                continue
    return "unknown"


class Suite:
    def __init__(self):
        self.checks = []

    async def check(self, name, coro_fn):
        start = time.monotonic()
        try:
            detail = await asyncio.wait_for(coro_fn(), timeout=60)
            ok = True
        except Exception as e:  # record the failure, keep going
            detail = " ".join(f"{type(e).__name__}: {e}".split())[:300]
            ok = False
        secs = round(time.monotonic() - start, 2)
        self.checks.append({"name": name, "ok": ok, "detail": str(detail), "seconds": secs})
        print(f"{'PASS' if ok else 'FAIL'} {name}: {detail} ({secs}s)", flush=True)
        return ok


def expect(condition, message):
    if not condition:
        raise AssertionError(message)


async def run_mode(headless, url, suite, shots_dir):
    label = "headless" if headless else "headed"
    state = {}

    async def launch():
        # A launch can occasionally fail on a busy CI runner; try up to 3 times.
        last = None
        for attempt in range(1, 6):
            try:
                kwargs = {}
                if os.environ.get("CHROME_PATH"):
                    kwargs["browser_executable_path"] = os.environ["CHROME_PATH"]
                state["browser"] = await uc.start(headless=headless, sandbox=SANDBOX, **kwargs)
                return f"browser started ({label})" + (f" on attempt {attempt}" if attempt > 1 else "")
            except Exception as e:
                last = e
                print(f"launch ({label}) attempt {attempt} failed: {' '.join(str(e).split())[:120]}", flush=True)
                await asyncio.sleep(3)
        raise last

    if not await suite.check(f"launch ({label})", launch):
        for name in ("navigate", "select", "evaluate", "screenshot", "cookies"):
            suite.checks.append({"name": f"{name} ({label})", "ok": False, "detail": "skipped: launch failed", "seconds": 0})
            print(f"FAIL {name} ({label}): skipped: launch failed")
        return
    browser = state["browser"]
    try:
        async def navigate():
            state["tab"] = await browser.get(url)
            title = ""
            for _ in range(20):  # give the page up to ~10 s to finish loading
                title = await state["tab"].evaluate("document.title")
                if title == "Compat test page":
                    break
                await state["tab"].sleep(0.5)
            href = await state["tab"].evaluate("location.href")
            expect(title == "Compat test page", f"unexpected title {title!r}, url {href!r}")
            return f"title = {title!r}"

        async def select():
            tab = state["tab"]
            h = await tab.select("#heading", timeout=10)
            expect(h is not None, "#heading not found")
            expect(h.text == "Hello nodriver", f"unexpected text {h.text!r}")
            items = await tab.select_all("li.item", timeout=10)
            expect(len(items) == 3, f"expected 3 items, got {len(items)}")
            missing = await tab.select("#does-not-exist", timeout=1)
            expect(missing is None, f"missing selector returned {missing!r}, expected None")
            return "#heading found, 3 li.item found, missing selector returned None"

        async def evaluate():
            tab = state["tab"]
            n = await tab.evaluate("document.querySelectorAll('li').length")
            expect(n == 3, f"expected 3, got {n!r}")
            data = json.loads(await tab.evaluate("JSON.stringify({ok: true, n: 3})"))
            expect(data == {"ok": True, "n": 3}, f"unexpected value {data!r}")
            ua = await tab.evaluate("navigator.userAgent")
            state["ua"] = ua
            if headless:
                expect("HeadlessChrome" in ua, f"headless user agent was {ua!r}")
            else:
                expect("HeadlessChrome" not in ua and "Chrome/" in ua, f"headed user agent was {ua!r}")
            return f"list length 3, JSON round-trip ok, user agent: {ua}"

        async def screenshot():
            path = shots_dir / f"{label}.png"
            await state["tab"].save_screenshot(str(path), format="png")
            expect(path.exists(), "screenshot file not created")
            size = path.stat().st_size
            expect(path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n", "file is not a PNG")
            expect(size > 1000, f"screenshot too small ({size} bytes)")
            return f"PNG written, {size} bytes"

        async def cookies():
            cookies = await browser.cookies.get_all()
            match = [c for c in cookies if c.name == "compat"]
            expect(match and match[0].value == "ok", f"cookie not found in {[c.name for c in cookies]}")
            saved = shots_dir / f"{label}-cookies.dat"
            await browser.cookies.save(str(saved))
            expect(saved.exists() and saved.stat().st_size > 0, "cookie file not written")
            return "cookie 'compat=ok' read, cookies saved to file"

        if await suite.check(f"navigate ({label})", navigate):
            await suite.check(f"select ({label})", select)
            await suite.check(f"evaluate ({label})", evaluate)
            await suite.check(f"screenshot ({label})", screenshot)
            await suite.check(f"cookies ({label})", cookies)
        else:
            for name in ("select", "evaluate", "screenshot", "cookies"):
                suite.checks.append({"name": f"{name} ({label})", "ok": False, "detail": "skipped: navigate failed", "seconds": 0})
    finally:
        browser.stop()
        await asyncio.sleep(2)


async def main_async(shots_dir):
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_address[1]}/"
    suite = Suite()
    await run_mode(True, url, suite, shots_dir)
    await run_mode(False, url, suite, shots_dir)
    server.shutdown()
    return suite.checks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/latest.json")
    ap.add_argument("--channel", default=os.environ.get("CHROME_CHANNEL", "stable"),
                    help="Chrome channel that was tested: stable or beta (recorded in the result)")
    a = ap.parse_args()
    shots_dir = Path(tempfile.mkdtemp(prefix="ndcompat_"))
    try:
        nd = md.version("nodriver")
    except md.PackageNotFoundError:
        nd = "unknown"
    chrome = chrome_version()
    print(f"nodriver {nd} | {chrome} | Python {platform.python_version()} | {platform.system()}", flush=True)
    checks = uc.loop().run_until_complete(main_async(shots_dir))
    passed = sum(1 for c in checks if c["ok"])
    result = {
        "date_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M"),
        "nodriver": nd,
        "chrome": chrome,
        "channel": a.channel,
        "python": platform.python_version(),
        "os": f"{platform.system()} {platform.release()}",
        "passed": passed,
        "total": len(checks),
        "ok": passed == len(checks),
        "checks": checks,
    }
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"\n{passed}/{len(checks)} checks passed")
    shutil.rmtree(shots_dir, ignore_errors=True)
    sys.exit(0 if result["ok"] else 1)


if __name__ == "__main__":
    main()
