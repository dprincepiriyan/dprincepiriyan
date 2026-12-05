"""Render a sandworm eating your contribution grid as an animated SVG.

Usage: GITHUB_TOKEN=... python scripts/sandworm.py <username> <out.svg>
"""
import json
import os
import sys
import urllib.request

CELL, GAP, PAD_X, PAD_Y = 11, 3, 20, 40
STEP = CELL + GAP
SEC_PER_CELL = 0.06
PAUSE = 2.0  # seconds the empty grid rests before spice regrows
SEGMENTS = 9
EMPTY = "#2e2418"
SPICE = {"NONE": EMPTY, "FIRST_QUARTILE": "#7a4a1e", "SECOND_QUARTILE": "#b8651f",
         "THIRD_QUARTILE": "#e0822a", "FOURTH_QUARTILE": "#ffb347"}

QUERY = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{contributionLevel}}}}}}"""


def graphql(query, user, token):
    """Run a query taking $u:String! and return its `user` object."""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"u": user}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    body = json.load(urllib.request.urlopen(req, timeout=30))
    if body.get("errors") or not (body.get("data") or {}).get("user"):
        sys.exit(f"GitHub API error: {body.get('errors') or 'user not found'}")
    return body["data"]["user"]


def fetch(user, token):
    cal = graphql(QUERY, user, token)["contributionsCollection"]["contributionCalendar"]
    weeks = [[d["contributionLevel"] for d in w["contributionDays"]] for w in cal["weeks"]]
    return weeks, cal["totalContributions"]


def worm_route(weeks):
    """Snake down one column, up the next. Returns [(x, y, level)] in eating order."""
    route = []
    for c, days in enumerate(weeks):
        rows = range(len(days)) if c % 2 == 0 else reversed(range(len(days)))
        for r in rows:
            route.append((PAD_X + c * STEP + CELL / 2, PAD_Y + r * STEP + CELL / 2, days[r]))
    return route


def render(weeks, total):
    route = worm_route(weeks)
    width = PAD_X * 2 + len(weeks) * STEP
    height = PAD_Y + 7 * STEP + 30
    lead = 2 * SEGMENTS * STEP  # worm starts fully off-screen left
    x0, y0, _ = route[0]
    xn, yn, _ = route[-1]
    # path: enter from left, visit each cell (all hops are STEP long), exit right
    pts = [(x0 - lead, y0)] + [(x, y) for x, y, _ in route] + [(xn + lead, yn)]
    path = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    path_len = lead * 2 + (len(route) - 1) * STEP
    move = path_len / STEP * SEC_PER_CELL
    lag = SEGMENTS * SEC_PER_CELL  # tail finishes this much after the head
    dur = move + lag + PAUSE
    m = move / dur  # fraction of the cycle the head spends moving
    head_start = (SEGMENTS - 1) * SEC_PER_CELL / dur  # head runs ahead of the tail by this fraction

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
           f'role="img" aria-label="A sandworm eating {total} contributions">',
           f'<rect width="{width}" height="{height}" rx="10" fill="#1a120b"/>',
           f'<text x="{PAD_X}" y="26" fill="#e8a35a" font-family="Futura,\'Century Gothic\',\'Trebuchet MS\',sans-serif" '
           f'font-size="13" letter-spacing="4">SHAI-HULUD HAS HARVESTED {total} SPICE THIS YEAR</text>']

    for i, (x, y, level) in enumerate(route):
        color = SPICE.get(level, EMPTY)
        rect = f'<rect x="{x - CELL / 2:.1f}" y="{y - CELL / 2:.1f}" width="{CELL}" height="{CELL}" rx="2" fill="{color}"'
        if color == EMPTY:
            out.append(rect + "/>")
            continue
        t = (lead + i * STEP) / path_len * m - head_start  # moment the head reaches this cell
        out.append(rect + f'><animate attributeName="fill" dur="{dur:.2f}s" repeatCount="indefinite" '
                   f'values="{color};{color};{EMPTY};{EMPTY}" keyTimes="0;{t:.4f};{min(t + 0.002, 1):.4f};1"/></rect>')

    # tail first so the head draws on top; negative begins start every segment mid-path, one cell apart
    for k in reversed(range(SEGMENTS)):
        r = 7 if k == 0 else 6 - k * 0.45
        fill = "#5a3a22" if k == 0 else ("#8b6440" if k % 2 else "#7a5534")
        extra = ' stroke="#f6e2c0" stroke-width="2" stroke-dasharray="1.5 1.5"' if k == 0 else ""
        out.append(f'<circle r="{r:.1f}" fill="{fill}"{extra}>'
                   f'<animateMotion path="{path}" dur="{dur:.2f}s" begin="{-(SEGMENTS - 1 - k) * SEC_PER_CELL:.2f}s" repeatCount="indefinite" '
                   f'calcMode="linear" keyPoints="0;1;1" keyTimes="0;{m:.4f};1"/></circle>')
    out.append("</svg>")
    return "\n".join(out)


if __name__ == "__main__":
    user, dest = sys.argv[1], sys.argv[2]
    weeks, total = fetch(user, os.environ["GITHUB_TOKEN"])
    os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
    with open(dest, "w") as f:
        f.write(render(weeks, total))
