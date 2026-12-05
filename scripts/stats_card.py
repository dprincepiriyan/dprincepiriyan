"""Render a desert-themed GitHub stats + top languages card as an SVG.

Usage: GITHUB_TOKEN=... python scripts/stats_card.py <username> <out.svg>
"""
import os
import sys
from html import escape

from sandworm import graphql

# shortcut: only the first 100 owned repos are counted, paginate if you ever pass 100
QUERY = """query($u:String!){user(login:$u){
followers{totalCount}
contributionsCollection{totalCommitContributions totalPullRequestContributions
  totalIssueContributions totalPullRequestReviewContributions restrictedContributionsCount
  contributionCalendar{totalContributions}}
repositories(ownerAffiliations:OWNER,isFork:false,first:100){totalCount nodes{stargazerCount
  languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}}}"""

W, H = 782, 230
BG, CARD_LINE, CREAM, SAND, DIM = "#1a120b", "#3b2f22", "#f6e2c0", "#e8a35a", "#b08a62"
LANG_COLORS = ["#ffb347", "#e0822a", "#b8651f", "#d9a066", "#8a4a2c", "#f6e2c0"]
FONT = "Futura,'Century Gothic','Avenir Next','Trebuchet MS',sans-serif"
TOP_LANGS = 6


def summarize(user):
    cc = user["contributionsCollection"]
    repos = user["repositories"]
    sizes = {}
    for repo in repos["nodes"]:
        for e in repo["languages"]["edges"]:
            sizes[e["node"]["name"]] = sizes.get(e["node"]["name"], 0) + e["size"]
    total = sum(sizes.values()) or 1
    langs = sorted(sizes.items(), key=lambda kv: -kv[1])[:TOP_LANGS]
    stats = [
        ("Contributions", cc["contributionCalendar"]["totalContributions"]),
        ("Commits", cc["totalCommitContributions"] + cc["restrictedContributionsCount"]),
        ("Pull requests", cc["totalPullRequestContributions"]),
        ("Issues", cc["totalIssueContributions"]),
        ("Reviews", cc["totalPullRequestReviewContributions"]),
        ("Stars earned", sum(r["stargazerCount"] for r in repos["nodes"])),
        ("Repositories", repos["totalCount"]),
        ("Followers", user["followers"]["totalCount"]),
    ]
    return stats, [(name, size / total * 100) for name, size in langs]


def fmt(n):
    return f"{n / 1000:.1f}k" if n >= 10000 else f"{n:,}"


def render(stats, langs):
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
           f'role="img" aria-label="GitHub stats and top languages">',
           "<style>",
           f"text {{ font-family: {FONT}; }}",
           ".in { animation: rise .8s ease-out backwards; }",
           "@keyframes rise { from { opacity: 0; transform: translateY(6px) } }",
           ".bar { animation: grow 1.4s cubic-bezier(.2,.8,.2,1) backwards; transform-box: fill-box; }",
           "@keyframes grow { from { transform: scaleX(0) } }",
           "</style>",
           f'<rect width="{W}" height="{H}" rx="10" fill="{BG}"/>',
           f'<text x="24" y="34" fill="{SAND}" font-size="13" letter-spacing="4">SPICE LEDGER · LAST 12 MONTHS</text>',
           f'<text x="470" y="34" fill="{SAND}" font-size="13" letter-spacing="4">TOP LANGUAGES</text>',
           f'<line x1="440" y1="22" x2="440" y2="{H - 22}" stroke="{CARD_LINE}"/>']

    # stats: two columns of four
    for i, (label, value) in enumerate(stats):
        col, row = divmod(i, 4)
        x, y = 24 + col * 205, 74 + row * 42
        out.append(f'<g class="in" style="animation-delay:{i * 0.08:.2f}s">'
                   f'<rect x="{x}" y="{y - 13}" width="3" height="18" rx="1.5" fill="{LANG_COLORS[i % 3]}"/>'
                   f'<text x="{x + 14}" y="{y + 1}" fill="{DIM}" font-size="12" letter-spacing="1">{label.upper()}</text>'
                   f'<text x="{x + 186}" y="{y + 2}" fill="{CREAM}" font-size="18" font-weight="700" '
                   f'text-anchor="end">{fmt(value)}</text></g>')

    # languages: one stacked bar, then a list
    bar_x, bar_w, x = 470, 288, 470
    out.append(f'<clipPath id="bar"><rect x="{bar_x}" y="52" width="{bar_w}" height="10" rx="5"/></clipPath>'
               f'<rect x="{bar_x}" y="52" width="{bar_w}" height="10" rx="5" fill="{CARD_LINE}"/>'
               f'<g clip-path="url(#bar)"><g class="bar">')
    for i, (name, pct) in enumerate(langs):
        w = bar_w * pct / 100
        out.append(f'<rect x="{x:.1f}" y="52" width="{w + 0.5:.1f}" height="10" fill="{LANG_COLORS[i]}"/>')
        x += w
    out.append("</g></g>")
    for i, (name, pct) in enumerate(langs):
        col, row = divmod(i, 3)
        lx, ly = 470 + col * 150, 100 + row * 44
        out.append(f'<g class="in" style="animation-delay:{0.3 + i * 0.08:.2f}s">'
                   f'<circle cx="{lx + 5}" cy="{ly - 4}" r="5" fill="{LANG_COLORS[i]}"/>'
                   f'<text x="{lx + 17}" y="{ly}" fill="{CREAM}" font-size="13">{escape(name)}</text>'
                   f'<text x="{lx + 17}" y="{ly + 15}" fill="{DIM}" font-size="11">{pct:.1f}%</text></g>')
    if not langs:
        out.append(f'<text x="470" y="100" fill="{DIM}" font-size="12">No languages yet</text>')
    out.append("</svg>")
    return "\n".join(out)


if __name__ == "__main__":
    user, dest = sys.argv[1], sys.argv[2]
    stats, langs = summarize(graphql(QUERY, user, os.environ["GITHUB_TOKEN"]))
    os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
    with open(dest, "w") as f:
        f.write(render(stats, langs))
