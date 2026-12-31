"""
Add the latest smoke-test results (stable Chrome, and Chrome Beta if present)
to results/history.json and refresh the results tables and badges in README.md.

  python tests/update_readme.py results/latest-stable.json [results/latest-beta.json] [run_url]
"""
import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HISTORY = ROOT / "results" / "history.json"
README = ROOT / "README.md"
BADGES = {"stable": ROOT / "results" / "badge.svg", "beta": ROOT / "results" / "badge-beta.svg"}
START, END = "<!-- RESULTS:START -->", "<!-- RESULTS:END -->"
KEEP = 120  # about two months of daily runs on two channels
CHANNELS = ("stable", "beta")


def ist(date_utc):
    t = dt.datetime.strptime(date_utc, "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc)
    return t.astimezone(dt.timezone(dt.timedelta(hours=5, minutes=30))).strftime("%Y-%m-%d %H:%M IST")


def short_chrome(v):
    return v.replace("Google Chrome ", "").replace("Chromium ", "")


def channel_of(entry):
    return entry.get("channel") or "stable"


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def text_width(s):
    return int(len(s) * 6.6) + 12


def badge_svg(label, message, color):
    lw, mw = text_width(label), text_width(message)
    w = lw + mw
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="20" role="img" aria-label="{esc(label)}: {esc(message)}">
  <title>{esc(label)}: {esc(message)}</title>
  <linearGradient id="s" x2="0" y2="100%"><stop offset="0" stop-color="#bbb" stop-opacity=".1"/><stop offset="1" stop-opacity=".1"/></linearGradient>
  <clipPath id="r"><rect width="{w}" height="20" rx="3" fill="#fff"/></clipPath>
  <g clip-path="url(#r)">
    <rect width="{lw}" height="20" fill="#555"/>
    <rect x="{lw}" width="{mw}" height="20" fill="{color}"/>
    <rect width="{w}" height="20" fill="url(#s)"/>
  </g>
  <g fill="#fff" text-anchor="middle" font-family="Verdana,Geneva,DejaVu Sans,sans-serif" font-size="11">
    <text x="{lw / 2}" y="14">{esc(label)}</text>
    <text x="{lw + mw / 2}" y="14">{esc(message)}</text>
  </g>
</svg>
'''


def channel_lines(latest, channel):
    name = "stable Chrome" if channel == "stable" else "Chrome Beta"
    status = "passing" if latest["ok"] else "failing"
    color = "#2ea44f" if latest["ok"] else "#d73a49"
    label = f"nodriver {latest['nodriver']} + {name} {short_chrome(latest['chrome'])}"
    BADGES[channel].write_text(badge_svg(label, f"{latest['passed']}/{latest['total']} {status}", color), encoding="utf-8")
    lines = [
        f"### {name}",
        "",
        f"![nodriver + {name} status](results/{BADGES[channel].name})",
        "",
        f"Last run: **{latest['date_ist']}**. nodriver **{latest['nodriver']}**, {latest['chrome']}, "
        f"Python {latest['python']}, {latest['os']}. Result: **{latest['passed']}/{latest['total']} checks passed**.",
        "",
        "| Check | Result | Detail |",
        "|---|---|---|",
    ]
    for c in latest["checks"]:
        detail = str(c["detail"]).replace("|", "\\|")
        lines.append(f"| {c['name']} | {'✅ pass' if c['ok'] else '❌ fail'} | {detail} |")
    lines.append("")
    return lines


def main():
    args = sys.argv[1:]
    run_url = ""
    if args and args[-1].startswith("http"):
        run_url = args.pop()
    history = json.loads(HISTORY.read_text(encoding="utf-8")) if HISTORY.exists() else []
    fresh = []
    for path in args:
        p = Path(path)
        if not p.exists():
            print(f"No result file {path}; skipping")
            continue
        latest = json.loads(p.read_text(encoding="utf-8"))
        latest.setdefault("channel", "stable")
        latest["date_ist"] = ist(latest["date_utc"])
        latest["run_url"] = run_url
        fresh.append(latest)
    if not fresh:
        sys.exit("No result files found")
    history = fresh[::-1] + history
    history = history[:KEEP]
    HISTORY.write_text(json.dumps(history, indent=2) + "\n", encoding="utf-8")

    lines = [START, ""]
    for channel in CHANNELS:
        latest = next((h for h in history if channel_of(h) == channel), None)
        if latest:
            lines += channel_lines(latest, channel)
    lines += ["### History", "", "| Date | Channel | nodriver | Chrome | Passed | Run |", "|---|---|---|---|---|---|"]
    for h in history:
        run = f"[log]({h['run_url']})" if h.get("run_url") else ""
        mark = "✅" if h["ok"] else "❌"
        lines.append(f"| {h.get('date_ist') or ist(h['date_utc'])} | {channel_of(h)} | {h['nodriver']} | {short_chrome(h['chrome'])} | {mark} {h['passed']}/{h['total']} | {run} |")
    lines.append(END)
    block = "\n".join(lines)

    readme = README.read_text(encoding="utf-8")
    a, b = readme.index(START), readme.index(END) + len(END)
    README.write_text(readme[:a] + block + readme[b:], encoding="utf-8")
    print("README updated: " + ", ".join(f"{f['channel']} {f['passed']}/{f['total']}" for f in fresh))


if __name__ == "__main__":
    main()
