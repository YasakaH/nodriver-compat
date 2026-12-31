#!/usr/bin/env python3
"""
Compare today's nodriver compatibility results with the last recorded state and,
when something changed, post a short alert to Bluesky and open an "ALERT:" issue.

A change is any of these, per Chrome channel (stable, beta):
  - the overall result flipped (pass -> fail, or fail -> pass)
  - a new nodriver version
  - a new Chrome version
The first time a channel is seen it is recorded as the baseline, with no alert.

  python3 tests/alerts.py --stable results/latest-stable.json --beta results/latest-beta.json \
      --run-url URL [--dry-run] [--simulate FILE]

  --dry-run        print what would be posted; no login, no post, no issue, state file unchanged
  --simulate FILE  use this JSON ({"stable": {...}, "beta": {...}}) instead of the result files,
                   to preview alert texts; only allowed together with --dry-run
  --check-login    log in to Bluesky and report the account; post nothing

State: results/alert-state.json (committed by the workflow).
Bluesky credentials: BSKY_HANDLE and BSKY_APP_PASSWORD environment variables, or a
credentials file given with --creds (handle on line 1, app password on line 2).
Credentials and tokens are never printed.
Standard library only.
"""
import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import unicodedata
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "results" / "alert-state.json"
REPO_URL = "https://github.com/YasakaH/nodriver-compat"
WORKAROUND_URL = REPO_URL + "#if-a-check-fails"
BOOKS_URL = "https://versatilesparks.qzz.io/books/playbook/?ref=compat-alert"
PDS = "https://bsky.social"
MAX_GRAPHEMES = 300
CHANNELS = ("stable", "beta")
CHANNEL_NAME = {"stable": "stable Chrome", "beta": "Chrome Beta"}

URL_RE = re.compile(r"https?://[^\s<>\"']+")
TRAILING = ".,;:!?)]}'\"…"


# ------------------------------------------------------------------ helpers
def short_chrome(v):
    return (v or "").replace("Google Chrome ", "").replace("Chromium ", "").replace(" beta", "").strip()


def grapheme_len(text):
    count, join_next = 0, False
    for ch in text:
        if ch == "\u200d":
            join_next = True
            continue
        if unicodedata.combining(ch) or 0xFE00 <= ord(ch) <= 0xFE0F or 0x1F3FB <= ord(ch) <= 0x1F3FF:
            continue
        if join_next:
            join_next = False
            continue
        count += 1
    return count


def build_facets(text):
    facets = []
    for m in URL_RE.finditer(text):
        url = m.group(0)
        while url and url[-1] in TRAILING:
            url = url[:-1]
        start = len(text[: m.start()].encode("utf-8"))
        end = start + len(url.encode("utf-8"))
        facets.append({"index": {"byteStart": start, "byteEnd": end},
                       "features": [{"$type": "app.bsky.richtext.facet#link", "uri": url}]})
    return facets


def snapshot(result):
    failed = [c["name"] for c in result.get("checks", []) if not c.get("ok")]
    return {
        "ok": bool(result.get("ok")),
        "nodriver": result.get("nodriver", "unknown"),
        "chrome": short_chrome(result.get("chrome", "unknown")),
        "passed": result.get("passed", 0),
        "total": result.get("total", 0),
        "failed": failed,
        "date_utc": result.get("date_utc", ""),
    }


def compare(prev, cur):
    """Return a list of change descriptions, or [] if nothing changed."""
    if prev is None:
        return []
    changes = []
    if prev["ok"] and not cur["ok"]:
        changes.append("pass->fail")
    elif not prev["ok"] and cur["ok"]:
        changes.append("fail->pass")
    if prev["nodriver"] != cur["nodriver"]:
        changes.append("new nodriver")
    if prev["chrome"] != cur["chrome"]:
        changes.append("new chrome")
    return changes


def failed_summary(failed, limit=3):
    if not failed:
        return ""
    shown = ", ".join(failed[:limit])
    if len(failed) > limit:
        shown += f" +{len(failed) - limit} more"
    return shown


def build_alert(channel, prev, cur, changes, run_url, with_books):
    name = CHANNEL_NAME[channel]
    cur_v = f"nodriver {cur['nodriver']} + {name} {cur['chrome']}"
    prev_v = f"nodriver {prev['nodriver']} + {name} {prev['chrome']}"
    if "pass->fail" in changes:
        head = f"nodriver alert: {cur['total'] - cur['passed']}/{cur['total']} checks FAIL with {cur_v}."
        what = failed_summary(cur["failed"], 2)
        if what:
            head += f" Failed: {what}."
    elif "fail->pass" in changes:
        head = f"nodriver alert: {cur['passed']}/{cur['total']} checks PASS again with {cur_v}."
    else:
        head = f"nodriver compat: new version, {cur_v} (was {prev_v}). {cur['passed']}/{cur['total']} checks passed."
    lines = [head, f"Run: {run_url}", f"Fixes: {WORKAROUND_URL}"]
    if with_books:
        lines.append(f"Book: {BOOKS_URL}")
    text = "\n".join(lines)

    # Keep within Bluesky's 300-grapheme limit, dropping the least important part first.
    def fits(t):
        return grapheme_len(t) <= MAX_GRAPHEMES
    def drop_failed_names(t):
        if cur["failed"] and " Failed: " in t:
            first, rest = t.split("\n", 1)
            first = first.replace(f" Failed: {failed_summary(cur['failed'], 2)}.", "")
            t = first + "\n" + rest
        return t
    if not fits(text) and with_books:
        text = drop_failed_names(text)  # the issue lists every failed check
    if not fits(text) and with_books:
        lines = [l for l in lines if not l.startswith("Book:")]
        text = "\n".join(lines)
    if not fits(text):
        text = drop_failed_names(text)

    if "pass->fail" in changes:
        title = f"ALERT: nodriver {cur['nodriver']} fails {cur['total'] - cur['passed']}/{cur['total']} checks with {name} {cur['chrome']}"
    elif "fail->pass" in changes:
        title = f"ALERT: nodriver {cur['nodriver']} passes again ({cur['passed']}/{cur['total']}) with {name} {cur['chrome']}"
    else:
        title = f"ALERT: new version tested: nodriver {cur['nodriver']} + {name} {cur['chrome']} ({cur['passed']}/{cur['total']} passed)"
    return {"channel": channel, "changes": changes, "title": title, "text": text}


def issue_body(alert, cur, run_url):
    rows = "\n".join(f"- {n}" for n in cur["failed"]) or "- none"
    fence = chr(96) * 3
    return (
        f"Automatic alert from the daily compatibility check.\n\n"
        f"- Change: {', '.join(alert['changes'])}\n"
        f"- nodriver: {cur['nodriver']}\n"
        f"- {CHANNEL_NAME[alert['channel']]}: {cur['chrome']}\n"
        f"- Result: {cur['passed']}/{cur['total']} checks passed\n"
        f"- Run log: {run_url}\n"
        f"- Fixes: {WORKAROUND_URL}\n\n"
        f"Failed checks:\n{rows}\n\n"
        f"Bluesky text:\n\n{fence}\n{alert['text']}\n{fence}\n"
    )


# ------------------------------------------------------------------ Bluesky
def read_creds(path):
    handle = os.environ.get("BSKY_HANDLE", "").strip()
    password = os.environ.get("BSKY_APP_PASSWORD", "").strip()
    if handle and password:
        return handle.lstrip("@"), password
    if path and os.path.exists(path):
        lines = [l.strip() for l in open(path, encoding="utf-8") if l.strip() and not l.startswith("#")]
        if len(lines) >= 2:
            return lines[0].lstrip("@"), lines[1]
    raise RuntimeError("Bluesky credentials not available (BSKY_HANDLE / BSKY_APP_PASSWORD).")


def xrpc(method, body, token=None):
    req = urllib.request.Request(PDS + "/xrpc/" + method, data=json.dumps(body).encode("utf-8"), method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("User-Agent", "nodriver-compat-alerts/1.0")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            d = json.loads(e.read().decode("utf-8"))
            msg = f"{d.get('error', '')}: {d.get('message', '')}".strip(": ")
        except Exception:
            msg = ""
        raise RuntimeError(f"{method} failed (HTTP {e.code}) {msg}".strip())
    except urllib.error.URLError as e:
        raise RuntimeError(f"{method} could not reach {PDS}: {e.reason}")


def bsky_login(creds_path):
    handle, password = read_creds(creds_path)
    s = xrpc("com.atproto.server.createSession", {"identifier": handle, "password": password})
    if not s.get("accessJwt") or not s.get("did"):
        raise RuntimeError("Bluesky login did not return a session.")
    return s


def bsky_post(session, text):
    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    rec = {"$type": "app.bsky.feed.post", "text": text, "createdAt": now, "langs": ["en"]}
    facets = build_facets(text)
    if facets:
        rec["facets"] = facets
    res = xrpc("com.atproto.repo.createRecord",
               {"repo": session["did"], "collection": "app.bsky.feed.post", "record": rec}, session["accessJwt"])
    uri = res.get("uri", "")
    return f"https://bsky.app/profile/{session.get('handle') or session['did']}/post/{uri.rsplit('/', 1)[-1]}"


def open_issue(alert, body):
    cmd = ["gh", "issue", "create", "--title", alert["title"], "--body", body, "--label", "alert"]
    out = subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT)
    if out.returncode != 0 and "label" in out.stderr.lower():
        out = subprocess.run(cmd[:-2], capture_output=True, text=True, cwd=ROOT)
    if out.returncode != 0:
        raise RuntimeError("gh issue create failed: " + out.stderr.strip()[:300])
    return out.stdout.strip()


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stable", default="results/latest-stable.json")
    ap.add_argument("--beta", default="results/latest-beta.json")
    ap.add_argument("--run-url", default="")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--simulate")
    ap.add_argument("--check-login", action="store_true")
    ap.add_argument("--creds", default="")
    ap.add_argument("--no-issues", action="store_true", help="do not open GitHub issues")
    a = ap.parse_args()

    if a.check_login:
        s = bsky_login(a.creds)
        print(f"Bluesky login OK: @{s.get('handle')}")
        return 0
    if a.simulate and not a.dry_run:
        sys.exit("--simulate is only allowed with --dry-run")

    state = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {"channels": {}, "alerts_sent": 0}
    state.setdefault("channels", {})
    state.setdefault("alerts_sent", 0)

    results = {}
    if a.simulate:
        sim = json.loads(Path(a.simulate).read_text(encoding="utf-8"))
        results = {c: sim[c] for c in CHANNELS if c in sim}
    else:
        for c, path in (("stable", a.stable), ("beta", a.beta)):
            p = Path(path)
            if p.exists():
                results[c] = json.loads(p.read_text(encoding="utf-8"))
            else:
                print(f"WARNING: no result file for {c} ({path}); channel skipped")

    alerts, new_state = [], dict(state["channels"])
    sent = state["alerts_sent"]
    for c in CHANNELS:
        if c not in results:
            continue
        cur = snapshot(results[c])
        prev = state["channels"].get(c)
        changes = compare(prev, cur)
        if prev is None:
            print(f"{c}: first result recorded as baseline (nodriver {cur['nodriver']}, Chrome {cur['chrome']}, "
                  f"{cur['passed']}/{cur['total']}). No alert.")
        elif not changes:
            print(f"{c}: no change (nodriver {cur['nodriver']}, Chrome {cur['chrome']}, {cur['passed']}/{cur['total']}). No alert.")
        else:
            sent += 1
            with_books = "pass->fail" in changes and sent % 3 == 0
            alerts.append((build_alert(c, prev, cur, changes, a.run_url, with_books), cur))
            print(f"{c}: CHANGE {', '.join(changes)}")
        new_state[c] = cur

    errors = 0
    for alert, cur in alerts:
        print("-" * 60)
        print(f"Issue title: {alert['title']}")
        print(f"Bluesky text ({grapheme_len(alert['text'])}/{MAX_GRAPHEMES} chars):")
        print(alert["text"])
        print("-" * 60)
        if a.dry_run:
            continue
        try:
            session = bsky_login(a.creds)
            print("Posted to Bluesky: " + bsky_post(session, alert["text"]))
        except Exception as e:
            errors += 1
            print(f"ERROR posting to Bluesky: {e}", file=sys.stderr)
        if not a.no_issues:
            try:
                print("Opened issue: " + open_issue(alert, issue_body(alert, cur, a.run_url)))
            except Exception as e:
                errors += 1
                print(f"ERROR opening issue: {e}", file=sys.stderr)

    if not alerts:
        print("No alerts.")
    if a.dry_run:
        print("DRY RUN: nothing posted, no issue opened, state file not changed.")
        return 0
    state["channels"] = new_state
    state["alerts_sent"] = sent
    STATE.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    print("State saved to results/alert-state.json")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
