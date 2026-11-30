#!/usr/bin/env python3
"""Build assets/telemetry.svg: compact metrics + all-time contribution growth graph.

    uv run --no-project --with fonttools python scripts/build_telemetry.py

Data comes from GitHub's GraphQL API, real numbers only:
  - GITHUB_TOKEN set (GitHub Actions)  -> direct HTTPS call
  - otherwise                          -> `gh api graphql` (your local gh login)
"""
import datetime as dt
import math
import json
import os
import subprocess
import urllib.request

from build_cards import (ACCENT, ACCENT_HI, ASSETS, DEEP, DIM, DIVIDER, MONO, MUTED,
                         SANS_BOLD, SANS_MED, STROKE, SURF0, SURF1, TEXT)

USER = os.environ.get("GITHUB_USERNAME", "itxmjr")
CAL = "contributionCalendar { totalContributions weeks { contributionDays { contributionCount date } } }"


def gql(query):
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req = urllib.request.Request(
            "https://api.github.com/graphql",
            data=json.dumps({"query": query}).encode(),
            headers={"Authorization": f"Bearer {token}", "User-Agent": "profile-telemetry"},
        )
        with urllib.request.urlopen(req, timeout=30) as r:
            out = json.load(r)
    else:
        out = json.loads(subprocess.run(["gh", "api", "graphql", "-f", f"query={query}"],
                                        check=True, capture_output=True, text=True).stdout)
    if out.get("errors"):
        raise SystemExit(f"GraphQL error: {out['errors']}")
    return out["data"]["user"]


def fetch():
    base = gql(f"""{{ user(login: "{USER}") {{
      createdAt
      repositories(ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false) {{ totalCount }}
      contributionsCollection {{
        totalCommitContributions totalPullRequestContributions totalIssueContributions
        {CAL}
      }} }} }}""")
    # All-time calendar: one aliased query per year since the account was created.
    start = int(base["createdAt"][:4])
    now = dt.datetime.now(dt.timezone.utc)
    parts = []
    for y in range(start, now.year + 1):
        end = min(dt.datetime(y, 12, 31, 23, 59, 59, tzinfo=dt.timezone.utc), now)
        parts.append(f'y{y}: contributionsCollection(from: "{y}-01-01T00:00:00Z", '
                     f'to: "{end.strftime("%Y-%m-%dT%H:%M:%SZ")}") {{ {CAL} }}')
    years = gql(f'{{ user(login: "{USER}") {{ {" ".join(parts)} }} }}')
    return base, years


def days_of(cal):
    return [(d["date"], d["contributionCount"]) for w in cal["weeks"] for d in w["contributionDays"]]


def streaks(all_days):
    days = sorted(dict(all_days).items())
    longest = run = 0
    for _, c in days:
        run = run + 1 if c > 0 else 0
        longest = max(longest, run)
    current, i = 0, len(days) - 1
    if i >= 0 and days[i][1] == 0:  # today doesn't break the streak until it's over
        i -= 1
    while i >= 0 and days[i][1] > 0:
        current += 1
        i -= 1
    return current, longest


def smooth(points):
    d = [f"M {points[0][0]:.1f} {points[0][1]:.1f}"]
    base = max(p[1] for p in points)
    for i in range(len(points) - 1):
        p0, p1, p2 = points[max(0, i - 1)], points[i], points[i + 1]
        p3 = points[min(len(points) - 1, i + 2)]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, min(base, p1[1] + (p2[1] - p0[1]) / 6))
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, min(base, p2[1] - (p3[1] - p1[1]) / 6))
        d.append(f"C {c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} {p2[0]:.1f} {p2[1]:.1f}")
    return " ".join(d)


def next_month(d):
    return dt.date(d.year + (d.month == 12), d.month % 12 + 1, 1)


def build():
    base, years = fetch()
    cc = base["contributionsCollection"]
    all_days = [d for y in years.values() for d in days_of(y["contributionCalendar"])]
    total_all = sum(y["contributionCalendar"]["totalContributions"] for y in years.values())
    current, longest = streaks(all_days)
    stats = [(f"{total_all:,}", "Contributions"), (str(current), "Current streak"),
             (str(longest), "Longest streak"), (str(base["repositories"]["totalCount"]), "Public repos")]

    o = [f"""<defs>
  <linearGradient id="surf" x1="0%" y1="0%" x2="0%" y2="100%"><stop offset="0%" stop-color="{SURF0}"/><stop offset="100%" stop-color="{SURF1}"/></linearGradient>
  <linearGradient id="area" x1="0%" y1="0%" x2="0%" y2="100%"><stop offset="0%" stop-color="{ACCENT}" stop-opacity="0.30"/><stop offset="100%" stop-color="{DEEP}" stop-opacity="0"/></linearGradient>
  <linearGradient id="line" x1="0%" y1="0%" x2="100%" y2="0%"><stop offset="0%" stop-color="{DEEP}"/><stop offset="100%" stop-color="{ACCENT_HI}"/></linearGradient>
  <filter id="glow" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="2.2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
</defs>"""]

    # ── left: metrics ──
    updated = dt.datetime.now(dt.timezone.utc).strftime("updated %b %d").upper()
    o.append(f'<rect x="8" y="6" width="552" height="188" rx="18" fill="url(#surf)" stroke="{STROKE}" stroke-width="1.3"/>')
    o.append(f'<line x1="34" y1="7.2" x2="188" y2="7.2" stroke="{ACCENT}" stroke-opacity="0.55" stroke-width="1.3"/>')
    o.append(MONO.text("ENGINEERING TELEMETRY", 10.5, 36, 38, MUTED, ls=1.6))
    o.append(MONO.text(updated, 9.5, 532, 38, DIM, anchor="end", ls=1.2))
    for i, (big, label) in enumerate(stats):
        x = 36 + i * 128
        if i:
            o.append(f'<line x1="{x - 18}" y1="62" x2="{x - 18}" y2="118" stroke="{DIVIDER}"/>')
        o.append(SANS_BOLD.text(big, 30, x, 94, TEXT, ls=-0.4))
        o.append(SANS_MED.text(label, 12.5, x, 114, MUTED))
        if i == 1 and current:
            w = SANS_BOLD.width(big, 30, -0.4)
            o.append(f'<circle cx="{x + w + 9:.1f}" cy="74" r="3.2" fill="{ACCENT}" filter="url(#glow)">'
                     f'<animate attributeName="opacity" values="1;0.3;1" dur="2s" repeatCount="indefinite"/></circle>')
    o.append(f'<line x1="36" y1="138" x2="532" y2="138" stroke="{DIVIDER}"/>')
    o.append(MONO.text("LAST 12 MONTHS", 9.5, 36, 168, DIM, ls=1.2))
    row = (f'{cc["totalCommitContributions"]:,} commits  ·  {cc["totalPullRequestContributions"]:,} PRs  ·  '
           f'{cc["totalIssueContributions"]:,} issues')
    o.append(SANS_MED.text(row, 13, 532, 168, ACCENT_HI, anchor="end"))

    # ── right: all-time growth (cumulative line) over weekly activity bars ──
    gx0, gx1, gy0, gy1 = 610.0, 1164.0, 60.0, 150.0
    joined = base["createdAt"][:10]
    daily = [(d, c) for d, c in sorted(dict(all_days).items()) if d >= joined]
    weeks = [daily[i:i + 7] for i in range(0, len(daily), 7)]
    weekly = [sum(c for _, c in w) for w in weeks]
    cum, run = [], 0
    for v in weekly:
        run += v
        cum.append(run)
    nw = len(weekly)
    xs = [gx0 + i / max(1, nw - 1) * (gx1 - gx0) for i in range(nw)]
    # log10 y-axis (labelled 10 / 100 / 1K): growth spans orders of magnitude
    top = math.log10(1 + max(cum[-1], 10))
    ly_of = lambda c: gy1 - math.log10(1 + c) / top * (gy1 - gy0)
    pts = [(x, ly_of(c)) for x, c in zip(xs, cum)]
    curve = smooth(pts)
    lx, ly = pts[-1]

    o.append(f'<rect x="580" y="6" width="612" height="188" rx="18" fill="url(#surf)" stroke="{STROKE}" stroke-width="1.3"/>')
    o.append(f'<line x1="606" y1="7.2" x2="760" y2="7.2" stroke="{ACCENT}" stroke-opacity="0.55" stroke-width="1.3"/>')
    o.append(MONO.text("CONTRIBUTION GROWTH", 10.5, 610, 38, MUTED, ls=1.6))
    since = dt.date.fromisoformat(joined).strftime("%b %Y")
    o.append(SANS_MED.text(f"{total_all:,} all time · since {since}", 12.5, 1164, 38, ACCENT, anchor="end"))
    for tick in (10, 100, 1000, 10000):
        if tick <= cum[-1]:
            y = ly_of(tick)
            o.append(f'<line x1="{gx0 + 22}" y1="{y:.1f}" x2="{gx1}" y2="{y:.1f}" stroke="{DIVIDER}" stroke-dasharray="2 6"/>')
            o.append(MONO.text(f"{tick // 1000}K" if tick >= 1000 else str(tick), 8, gx0, y + 3, DIM))
    o.append(f'<line x1="{gx0}" y1="{gy1}" x2="{gx1}" y2="{gy1}" stroke="{DIVIDER}"/>')
    # weekly activity bars (square-root scale so quiet weeks stay visible next to busy ones)
    vmax = max(max(weekly), 1)
    bw = max(1.5, (gx1 - gx0) / nw - 1.6)
    for x, v in zip(xs, weekly):
        if v:
            h = (v / vmax) ** 0.5 * 0.5 * (gy1 - gy0)
            o.append(f'<rect x="{x - bw / 2:.1f}" y="{gy1 - h:.1f}" width="{bw:.1f}" height="{h:.1f}" rx="1" fill="{ACCENT}" fill-opacity="0.22"/>')
    # quarter labels
    first = dt.date.fromisoformat(daily[0][0])
    last = dt.date.fromisoformat(daily[-1][0])
    span = (last - first).days or 1
    m = next_month(first)
    while m <= last:
        x = gx0 + (m - first).days / span * (gx1 - gx0)
        if m.month in (1, 4, 7, 10) and x < gx1 - 20:
            o.append(MONO.text(m.strftime("%b '%y").upper(), 8.5, x, 174, DIM, anchor="middle", ls=0.6))
        m = next_month(m)
    o.append(f'<path d="{curve} L {lx:.1f} {gy1} L {pts[0][0]:.1f} {gy1} Z" fill="url(#area)"/>')
    o.append(f'<path d="{curve}" stroke="url(#line)" stroke-width="2.4" stroke-linecap="round" pathLength="1" '
             f'stroke-dasharray="1 1" stroke-dashoffset="1">'
             f'<animate attributeName="stroke-dashoffset" from="1" to="0" dur="1.6s" fill="freeze"/></path>')
    o.append(f'<circle r="3.4" fill="#f5f3ff" filter="url(#glow)"><animateMotion path="{curve}" dur="7s" repeatCount="indefinite"/></circle>')
    o.append(f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="8" fill="{ACCENT}" fill-opacity="0.22">'
             f'<animate attributeName="r" values="5;10;5" dur="2.4s" repeatCount="indefinite"/></circle>')
    o.append(f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="3.5" fill="{ACCENT}"/>')

    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 200" width="100%" role="img" fill="none">\n'
           + "\n".join(o) + "\n</svg>\n")
    (ASSETS / "telemetry.svg").write_text(svg)
    print(f"wrote assets/telemetry.svg  ({len(svg) // 1024} KB) · all-time {total_all}, streak {current}/{longest}")


if __name__ == "__main__":
    build()
