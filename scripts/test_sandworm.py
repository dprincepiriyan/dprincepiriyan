import re
import xml.etree.ElementTree as ET

from sandworm import SPICE, render, worm_route

levels = list(SPICE)
weeks = [[levels[(c * 7 + r) % 5] for r in range(7)] for c in range(53)]
svg = render(weeks, 123)
ET.fromstring(svg)  # well-formed

# worm visits every cell once, each hop one step long
route = worm_route(weeks)
assert len(route) == 53 * 7
assert all(abs(a[0] - b[0]) + abs(a[1] - b[1]) == 14 for a, b in zip(route, route[1:]))

# every eat moment lands inside the head's moving window, in order
times = [float(t.split(";")[1]) for t in re.findall(r'keyTimes="(0;[^"]+)"', svg) if t.count(";") == 3]
m = float(re.search(r'keyPoints="0;1;1" keyTimes="0;([\d.]+);1"', svg).group(1))
assert times == sorted(times) and 0 < times[0] and times[-1] < m, (times[:3], m)
print("ok", len(times), "spice cells")

# stats card: summarize + render on fake API data
from stats_card import render as render_card, summarize

repo = lambda stars, langs: {"stargazerCount": stars, "languages": {"edges": [{"size": s, "node": {"name": n}} for n, s in langs]}}
user = {"followers": {"totalCount": 7},
        "contributionsCollection": {"totalCommitContributions": 400, "restrictedContributionsCount": 50,
            "totalPullRequestContributions": 12, "totalIssueContributions": 3, "totalPullRequestReviewContributions": 1,
            "contributionCalendar": {"totalContributions": 587}},
        "repositories": {"totalCount": 2, "nodes": [repo(2, [("Java", 600), ("Python", 300)]), repo(0, [("Java", 100), ("C++", 0)])]}}
stats, langs = summarize(user)
assert dict(stats)["Commits"] == 450 and dict(stats)["Stars earned"] == 2
assert langs[0] == ("Java", 70.0) and abs(sum(p for _, p in langs) - 100) < 1e-9
ET.fromstring(render_card(stats, langs))
ET.fromstring(render_card(stats, []))  # brand-new account with no code
print("ok stats card")
