"""Offline check for stats.render: empty and busy accounts must both produce valid SVG."""
import xml.etree.ElementTree as ET
from datetime import date

from stats import compact, render


def user(langs):
    return {
        "createdAt": "2018-07-29T12:41:45Z",
        "followers": {"totalCount": 1234},
        "repositories": {"totalCount": len(langs), "nodes": [
            {"name": "repo", "languages": {"edges": [{"size": s, "node": {"name": n}}]}} for n, s in langs]
            + [{"name": "Faarrel", "languages": {"edges": [{"size": 10**6, "node": {"name": "Python"}}]}}]},
        "contributionsCollection": {"totalCommitContributions": 5, "contributionCalendar": {
            "totalContributions": 211}},
    }


empty = render(user([]), today=date(2026, 12, 8))
ET.fromstring(empty)
assert ">0<" in empty and 'class="bar"' not in empty

busy = render(user([("TypeScript", 900), ("C++", 50), ("A&B", 50)]), today=date(2026, 12, 8))
ET.fromstring(busy)  # raises if the XML is broken (e.g. unescaped language names)
assert busy.count('class="bar"') == 3
assert 'width="276.0"' in busy  # biggest language fills its track
assert ">8<" in busy  # 2018-07-29 -> 2026-12-08 is 8 full years
assert ">3<" in busy and "Python" not in busy  # profile repo is ignored

assert compact(999) == "999" and compact(1000) == "1K" and compact(1234) == "1.2K"
print("ok")
