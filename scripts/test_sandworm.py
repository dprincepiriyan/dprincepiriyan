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
