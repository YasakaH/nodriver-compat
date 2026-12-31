"""
Add the latest smoke-test result to results/history.json and refresh the
results table and badge in README.md.

  python tests/update_readme.py results/latest.json
"""
import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HISTORY = ROOT / "results" / "history.json"
README = ROOT / "README.md"
BADGE = ROOT / "results" / "badge.svg"
START, END = "<!-- RESULTS:START -->", "<!-- RESULTS:END -->"
KEEP = 52  # one year of weekly runs


def ist(date_utc):
    t = dt.datetime.strptime(date_utc, "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc)
    return t.astimezone(dt.timezone(dt.timedelta(hours=5, minutes=30))).strftime("%Y-%m-%d %H:%M IST")


def short_chrome(v):
    return v.replace("Google Chrome ", "").replace("Chromium ", "")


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


def main():
    latest = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    history = json.loads(HISTORY.read_text(encoding="utf-8")) if HISTORY.exists() else []
    latest["date_ist"] = ist(latest["date_utc"])
    latest["run_url"] = sys.argv[2] if len(sys.argv) > 2 else ""
    history.insert(0, latest)
    history = history[:KEEP]
    HISTORY.write_text(json.dumps(history, indent=2) + "\n", encoding="utf-8")

    status = "passing" if latest["ok"] else "failing"
    color = "#2ea44f" if latest["ok"] else "#d73a49"
    label = f"nodriver {latest['nodriver']} + Chrome {short_chrome(latest['chrome'])}"
    BADGE.write_text(badge_svg(label, f"{latest['passed']}/{latest['total']} {status}", color), encoding="utf-8")

    lines = [
        START,
        f"![compatibility status](results/badge.svg)",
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
    lines += ["", "### History", "", "| Date | nodriver | Chrome | Passed | Run |", "|---|---|---|---|---|"]
    for h in history:
        run = f"[log]({h['run_url']})" if h.get("run_url") else ""
        mark = "✅" if h["ok"] else "❌"
        lines.append(f"| {h.get('date_ist') or ist(h['date_utc'])} | {h['nodriver']} | {short_chrome(h['chrome'])} | {mark} {h['passed']}/{h['total']} | {run} |")
    lines.append(END)
    block = "\n".join(lines)

    readme = README.read_text(encoding="utf-8")
    a, b = readme.index(START), readme.index(END) + len(END)
    README.write_text(readme[:a] + block + readme[b:], encoding="utf-8")
    print(f"README updated: {latest['passed']}/{latest['total']} passed")


if __name__ == "__main__":
    main()
