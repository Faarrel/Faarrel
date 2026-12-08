"""Render assets/stats.svg (GitHub numbers, contribution graph, top languages) in the faarrel.my.id style.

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
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } }
      }
    }
    contributionsCollection {
      totalCommitContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { contributionCount date } }
      }
    }
  }
}"""

SANS = "Poppins, 'Segoe UI', -apple-system, Helvetica, Arial, sans-serif"
SHADES = ["#FFFFFF", "#D4D4D8", "#A1A1AA", "#71717A", "#52525B"]
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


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


def level(count, peak):
    # 0..4 like GitHub's graph, but scaled to this user's own busiest day
    if count == 0:
        return 0
    return min(4, 1 + int(3 * count / max(peak, 1)))


def render(u):
    repos = u["repositories"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    stars = sum(r["stargazerCount"] for r in repos["nodes"])
    joined = date.fromisoformat(u["createdAt"][:10])
    years = (date.today() - joined).days // 365

    langs = {}
    for r in repos["nodes"]:
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    total = sum(langs.values()) or 1
    top = sorted(langs.items(), key=lambda kv: -kv[1])[:5]

    stats = [
        (compact(cal["totalContributions"]), "CONTRIBUTIONS"),
        (compact(u["contributionsCollection"]["totalCommitContributions"]), "COMMITS"),
        (compact(repos["totalCount"]), "PUBLIC REPOS"),
        (str(years), "YEARS ON GITHUB"),
        (compact(u["followers"]["totalCount"]), "FOLLOWERS"),
    ]

    s = []
    a = s.append
    a('<svg xmlns="http://www.w3.org/2000/svg" width="840" height="452" viewBox="0 0 840 452" role="img" '
      f'aria-label="GitHub activity: {cal["totalContributions"]} contributions in the last year, '
      f'{repos["totalCount"]} public repos, {stars} stars, {u["followers"]["totalCount"]} followers. '
      f'Top languages: {escape(", ".join(n for n, _ in top))}.">')
    a('<style>'
      f'.sans{{font-family:{SANS};}}'
      '@keyframes rise{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}'
      '.in{animation:rise .8s cubic-bezier(.2,.7,.2,1) backwards}'
      '@keyframes pop{from{opacity:0}to{opacity:1}}'
      '.c{animation:pop .5s ease-out backwards}'
      '@keyframes grow{from{transform:scaleX(0)}to{transform:none}}'
      '.bar{transform-origin:28px 0;animation:grow 1.2s cubic-bezier(.2,.7,.2,1) .4s backwards}'
      '@media (prefers-reduced-motion:reduce){.in,.c,.bar{animation:none!important}}'
      '</style>')
    a('<defs><clipPath id="bar"><rect x="28" y="370" width="784" height="10" rx="5"/></clipPath></defs>')
    a('<rect x="0.5" y="0.5" width="839" height="451" rx="27.5" fill="#161618" stroke="#27272A"/>')

    # numbers
    for i, (num, label) in enumerate(stats):
        x = 28 + i * 160
        a(f'<g class="sans in" style="animation-delay:{0.05 * i:.2f}s">'
          f'<text x="{x}" y="70" font-size="30" font-weight="800" letter-spacing="-1" fill="#FFFFFF">{num}</text>'
          f'<text x="{x}" y="92" font-size="10" font-weight="600" letter-spacing="1.2" fill="#71717A">{label}</text></g>')
    a('<line x1="28" y1="120" x2="812" y2="120" stroke="#27272A"/>')

    # contribution graph
    weeks = cal["weeks"][-53:]
    peak = max((d["contributionCount"] for w in weeks for d in w["contributionDays"]), default=0)
    pitch, cell, gx, gy = 14.8, 11.5, 28, 178
    a(f'<text class="sans" x="28" y="152" font-size="10" font-weight="600" letter-spacing="1.2" fill="#71717A">CONTRIBUTION GRAPH</text>')
    a(f'<text class="sans" x="812" y="152" text-anchor="end" font-size="11" font-weight="500" fill="#A1A1AA">'
      f'{cal["totalContributions"]} contributions in the last year</text>')
    last_month = None
    fills = ["#202024", "#52525B", "#A1A1AA", "#D4D4D8", "#FFFFFF"]
    for wi, w in enumerate(weeks):
        first = date.fromisoformat(w["contributionDays"][0]["date"])
        if first.month != last_month and wi < len(weeks) - 2:
            if last_month is not None or first.day <= 7:
                a(f'<text class="sans" x="{gx + wi * pitch:.1f}" y="{gy - 8}" font-size="10" fill="#71717A">{MONTHS[first.month - 1]}</text>')
            last_month = first.month
        for d in w["contributionDays"]:
            wd = (date.fromisoformat(d["date"]).weekday() + 1) % 7  # Sunday on top, like GitHub
            lv = level(d["contributionCount"], peak)
            a(f'<rect class="c" style="animation-delay:{wi * 0.012:.3f}s" x="{gx + wi * pitch:.1f}" y="{gy + wd * pitch:.1f}" '
              f'width="{cell}" height="{cell}" rx="3" fill="{fills[lv]}"/>')
    ly = gy + 7 * pitch + 14
    a(f'<text class="sans" x="{812 - 36 - 5 * pitch - 8}" y="{ly + 9}" text-anchor="end" font-size="10" fill="#71717A">Less</text>')
    for i, f in enumerate(fills):
        a(f'<rect x="{812 - 36 - (5 - i) * pitch + (pitch - cell):.1f}" y="{ly}" width="{cell}" height="{cell}" rx="3" fill="{f}"/>')
    a(f'<text class="sans" x="812" y="{ly + 9}" text-anchor="end" font-size="10" fill="#71717A">More</text>')
    a('<line x1="28" y1="320" x2="812" y2="320" stroke="#27272A"/>')

    # languages
    a('<text class="sans" x="28" y="352" font-size="10" font-weight="600" letter-spacing="1.2" fill="#71717A">MOST USED LANGUAGES</text>')
    a('<g clip-path="url(#bar)"><g class="bar">')
    x = 28.0
    for i, (_, size) in enumerate(top):
        w = 784 * size / total
        a(f'<rect x="{x:.1f}" y="370" width="{w + 1:.1f}" height="10" fill="{SHADES[i]}"/>')
        x += w
    if x < 812:
        a(f'<rect x="{x:.1f}" y="370" width="{812 - x:.1f}" height="10" fill="#27272A"/>')
    a('</g></g>')
    x = 28
    for i, (name, size) in enumerate(top):
        label = f"{escape(name)} {100 * size / total:.1f}%"
        a(f'<circle cx="{x + 4}" cy="{408}" r="4" fill="{SHADES[i]}"/>'
          f'<text class="sans" x="{x + 14}" y="412" font-size="12" font-weight="500" fill="#D4D4D8">{escape(name)} '
          f'<tspan fill="#71717A">{100 * size / total:.1f}%</tspan></text>')
        x += 14 + int(len(label) * 7.2) + 26
    a('</svg>')
    return "\n".join(s) + "\n"


if __name__ == "__main__":
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("Set GITHUB_TOKEN")
    OUT.write_text(render(fetch(token)), encoding="utf-8")
    print(f"wrote {OUT}")
