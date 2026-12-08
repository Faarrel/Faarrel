"""Offline check for stats.render: empty and busy accounts must both produce valid SVG."""
import xml.etree.ElementTree as ET
from datetime import date, timedelta

from stats import compact, level, render


def user(counts, langs):
    start = date(2026, 1, 4)  # a Sunday
    weeks = [{"contributionDays": [{"date": str(start + timedelta(w * 7 + d)), "contributionCount": counts[(w * 7 + d) % len(counts)]}
                                   for d in range(7)]} for w in range(53)]
    return {
        "createdAt": "2018-07-29T12:41:45Z",
        "followers": {"totalCount": 1234},
        "repositories": {"totalCount": len(langs), "nodes": [
            {"stargazerCount": 3, "languages": {"edges": [{"size": s, "node": {"name": n}}]}} for n, s in langs]},
        "contributionsCollection": {"totalCommitContributions": 5, "contributionCalendar": {
            "totalContributions": sum(c for w in weeks for c in (d["contributionCount"] for d in w["contributionDays"])),
            "weeks": weeks}},
    }


for u in (user([0], []), user([0, 1, 5, 20], [("TypeScript", 900), ("C++", 50), ("A&B", 50)])):
    svg = render(u)
    ET.fromstring(svg)  # raises if the XML is broken (e.g. unescaped language names)
    assert svg.count('<rect class="c"') == 53 * 7

assert compact(999) == "999" and compact(1000) == "1K" and compact(1234) == "1.2K"
assert level(0, 10) == 0 and level(1, 10) == 1 and level(10, 10) == 4
print("ok")
