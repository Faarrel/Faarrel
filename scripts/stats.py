"""Render assets/stats.svg (GitHub numbers and top languages) in the faarrel.my.id style.

Run: GITHUB_TOKEN=... python scripts/stats.py   (the stats workflow runs it daily)
"""
import json
import os
import urllib.request
from datetime import date
from html import escape
from pathlib import Path

USER = os.environ.get("STATS_USER", "Faarrel")
OUT = Path(__file__).resolve().parent.parent / "assets" / "stats.svg"

QUERY = """
query($login: String!) {
  user(login: $login) {
    createdAt
    followers { totalCount }
    repositories(ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false, first: 100) {
      totalCount
      nodes { name languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } } }
    }
    contributionsCollection {
      totalCommitContributions
      contributionCalendar { totalContributions }
    }
  }
}"""

SANS = "Poppins, 'Segoe UI', -apple-system, Helvetica, Arial, sans-serif"
SHADES = ["#FFFFFF", "#D4D4D8", "#A1A1AA", "#71717A", "#52525B"]


def fetch(token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if body.get("errors") or not body.get("data", {}).get("user"):
        raise SystemExit(f"GitHub API error: {body.get('errors')}")
    return body["data"]["user"]


def compact(n):
    return f"{n / 1000:.1f}K".replace(".0K", "K") if n >= 1000 else str(n)


def render(u, today=None):
    repos = u["repositories"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    years = ((today or date.today()) - date.fromisoformat(u["createdAt"][:10])).days // 365

    langs = {}
    for r in repos["nodes"]:
        if r["name"] == USER:  # the profile repo's own generator script would skew the mix
            continue
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    total = sum(langs.values()) or 1
    top = sorted(langs.items(), key=lambda kv: -kv[1])[:5]
    biggest = top[0][1] if top else 1

    stats = [
        (compact(cal["totalContributions"]), "CONTRIBUTIONS (1Y)"),
        (compact(u["contributionsCollection"]["totalCommitContributions"]), "COMMITS (1Y)"),
        (str(len(langs)), "LANGUAGES USED"),
        (compact(repos["totalCount"]), "REPOSITORIES"),
        (str(years), "YEARS ON GITHUB"),
        (compact(u["followers"]["totalCount"]), "FOLLOWERS"),
    ]

    s = []
    a = s.append
    a('<svg xmlns="http://www.w3.org/2000/svg" width="840" height="240" viewBox="0 0 840 240" role="img" aria-label="'
      + escape("GitHub stats: " + ", ".join(f"{n} {l.lower()}" for n, l in stats)
               + ". Top languages: " + ", ".join(f"{n} {100 * v / total:.1f}%" for n, v in top) + ".") + '">')
    a('<style>'
      f'.sans{{font-family:{SANS};}}'
      '@keyframes rise{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:none}}'
      '.in{animation:rise .9s cubic-bezier(.16,1,.3,1) backwards}'
      '@keyframes grow{from{transform:scaleX(0)}to{transform:none}}'
      '.bar{transform-box:fill-box;transform-origin:left;animation:grow 1.2s cubic-bezier(.65,0,.35,1) backwards}'
      '@keyframes orbit{to{stroke-dashoffset:-100}}'
      '.orbit{animation:orbit 6s linear infinite}'
      '@media (prefers-reduced-motion:reduce){.in,.bar,.orbit{animation:none!important}}'
      '</style>')
    a('<rect x="0.5" y="0.5" width="839" height="239" rx="27.5" fill="#161618" stroke="#27272A"/>')
    a('<rect class="orbit" x="0.5" y="0.5" width="839" height="239" rx="27.5" fill="none" stroke="#FFFFFF" '
      'stroke-opacity="0.7" stroke-width="1.2" pathLength="100" stroke-dasharray="8 92" stroke-linecap="round"/>')

    lbl = 'font-size="10" font-weight="600" letter-spacing="1.4" fill="#71717A"'
    a(f'<text class="sans in" x="32" y="46" {lbl}>GITHUB STATS</text>')
    for i, (num, label) in enumerate(stats):
        x, y = 32 + (i % 3) * 150, 98 + (i // 3) * 84
        a(f'<g class="sans in" style="animation-delay:{0.1 + 0.06 * i:.2f}s">'
          f'<text x="{x}" y="{y}" font-size="36" font-weight="800" letter-spacing="-1.4" fill="#FFFFFF">{num}</text>'
          f'<text x="{x}" y="{y + 22}" {lbl}>{label}</text></g>')

    a('<line x1="500" y1="36" x2="500" y2="204" stroke="#27272A"/>')
    a(f'<text class="sans in" x="532" y="46" {lbl}>TOP LANGUAGES</text>')
    for i, (name, size) in enumerate(top):
        y = 82 + i * 30
        a(f'<g class="sans in" style="animation-delay:{0.3 + 0.08 * i:.2f}s">'
          f'<text x="532" y="{y}" font-size="13" font-weight="600" fill="#F4F4F5">{escape(name)}</text>'
          f'<text x="808" y="{y}" text-anchor="end" font-size="11" font-weight="500" fill="#71717A">{100 * size / total:.1f}%</text></g>')
        a(f'<rect x="532" y="{y + 8}" width="276" height="5" rx="2.5" fill="#27272A"/>')
        a(f'<rect class="bar" style="animation-delay:{0.5 + 0.12 * i:.2f}s" x="532" y="{y + 8}" '
          f'width="{max(276 * size / biggest, 5):.1f}" height="5" rx="2.5" fill="{SHADES[i]}"/>')
    a('</svg>')
    return "\n".join(s) + "\n"


if __name__ == "__main__":
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("Set GITHUB_TOKEN")
    OUT.write_text(render(fetch(token)), encoding="utf-8")
    print(f"wrote {OUT}")
