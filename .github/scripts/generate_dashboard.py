#!/usr/bin/env python3
"""
Generates the GitHub activity dashboard SVG for the profile README.

- Data source: GitHub GraphQL API, authenticated with the workflow's built-in GITHUB_TOKEN
  (public data only, no personal access token needed).
- Output: a self-contained SVG (no external fonts, images or scripts).
- Optional: wraps the contribution-snake SVG in the same dark panel so both assets match.

Standard library only.
"""
import argparse
import json
import os
import re
import sys
import urllib.request
from datetime import date, datetime, timezone
from xml.sax.saxutils import escape

API = "https://api.github.com/graphql"

BG, SURF, BORDER = "#080C14", "#161F2E", "#26384C"
TEAL, TEXT, MUTED = "#5EEAD4", "#F1F5F9", "#94A3B8"
RAMP = ["#5EEAD4", "#38BDF8", "#BAE6FD", "#94A3B8", "#475569"]
SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"

QUERY = """
query($login: String!, $after: String) {
  user(login: $login) {
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      totalPullRequestReviewContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
    repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100, after: $after) {
      totalCount
      pageInfo { hasNextPage endCursor }
      nodes { stargazerCount primaryLanguage { name } }
    }
  }
}
"""


def gql(token, login, after=None):
    body = json.dumps({"query": QUERY, "variables": {"login": login, "after": after}}).encode()
    req = urllib.request.Request(
        API,
        data=body,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "profile-dashboard-generator",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.load(resp)
    if "errors" in payload or not payload.get("data", {}).get("user"):
        raise RuntimeError(f"GraphQL error: {payload.get('errors') or 'user not found'}")
    return payload["data"]["user"]


def fetch(token, login):
    user = gql(token, login)
    repos = list(user["repositories"]["nodes"])
    page = user["repositories"]["pageInfo"]
    while page["hasNextPage"]:
        more = gql(token, login, page["endCursor"])["repositories"]
        repos += more["nodes"]
        page = more["pageInfo"]
    user["repositories"]["nodes"] = repos
    return user


def streaks(days):
    days = sorted(days, key=lambda d: d["date"])
    longest = run = 0
    for d in days:
        run = run + 1 if d["contributionCount"] > 0 else 0
        longest = max(longest, run)
    # current streak: walk back from today; a quiet "today" does not break an active streak
    current, i = 0, len(days) - 1
    if i >= 0 and days[i]["contributionCount"] == 0:
        i -= 1
    while i >= 0 and days[i]["contributionCount"] > 0:
        current += 1
        i -= 1
    return current, longest


def summarise(user):
    cc = user["contributionsCollection"]
    days = [d for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    current, longest = streaks(days)
    repos = user["repositories"]["nodes"]
    langs = {}
    for r in repos:
        if r.get("primaryLanguage"):
            name = r["primaryLanguage"]["name"]
            name = name if len(name) <= 12 else name[:11] + "\u2026"
            langs[name] = langs.get(name, 0) + 1
    ranked = sorted(langs.items(), key=lambda kv: (-kv[1], kv[0]))
    top, rest = ranked[:4], sum(v for _, v in ranked[4:])
    if rest:
        top.append(("Other", rest))
    return {
        "contributions": cc["contributionCalendar"]["totalContributions"],
        "commits": cc["totalCommitContributions"],
        "prs": cc["totalPullRequestContributions"],
        "issues": cc["totalIssueContributions"],
        "reviews": cc["totalPullRequestReviewContributions"],
        "repos": user["repositories"]["totalCount"],
        "stars": sum(r["stargazerCount"] for r in repos),
        "current": current,
        "longest": longest,
        "langs": top,
    }


def fmt(n):
    return f"{n:,}"


def days(n):
    return f"{n:,} day" + ("" if n == 1 else "s")


def segmented_bar(x, y, w, h, items, clip_id):
    """items: [(label, value)] -> bar + legend. Returns (svg, height_used)."""
    total = sum(v for _, v in items)
    out = [f'<clipPath id="{clip_id}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h/2}"/></clipPath>']
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h/2}" fill="{BORDER}"/>')
    if total > 0:
        out.append(f'<g clip-path="url(#{clip_id})">')
        cx = x
        for i, (_, v) in enumerate(items):
            seg = w * v / total
            if seg > 0:
                out.append(f'<rect x="{cx:.2f}" y="{y}" width="{max(seg - 2, 1):.2f}" height="{h}" fill="{RAMP[i % len(RAMP)]}"/>')
            cx += seg
        out.append("</g>")
    col_w = w / max(len(items), 1)
    for i, (label, v) in enumerate(items):
        lx = x + i * col_w
        pct = f"{round(100 * v / total)}%" if total else "0%"
        out.append(
            f'<circle cx="{lx + 6:.1f}" cy="{y + h + 28}" r="6" fill="{RAMP[i % len(RAMP)]}"/>'
            f'<text x="{lx + 20:.1f}" y="{y + h + 34}" font-family="{SANS}" font-size="18" fill="{TEXT}">{escape(label)} '
            f'<tspan fill="{MUTED}">{pct}</tspan></text>'
        )
    return "".join(out)


def render(login, s):
    W, P = 880, 24
    tile_w, tile_h, gap = 266.67, 96, 16
    tiles = [
        ("Contributions", fmt(s["contributions"]), "last 12 months"),
        ("Commits", fmt(s["commits"]), "last 12 months"),
        ("Pull requests", fmt(s["prs"]), "last 12 months"),
        ("Repositories", fmt(s["repos"]), "public, not forks"),
        ("Stars earned", fmt(s["stars"]), "across public repositories"),
        ("Longest streak", days(s["longest"]), f'current: {days(s["current"])}'),
    ]
    body = []
    for i, (label, value, sub) in enumerate(tiles):
        tx = P + (i % 3) * (tile_w + gap)
        ty = 84 + (i // 3) * (tile_h + gap)
        body.append(
            f'<g transform="translate({tx:.2f} {ty})">'
            f'<rect width="{tile_w:.2f}" height="{tile_h}" rx="12" fill="{SURF}" stroke="{BORDER}"/>'
            f'<text x="20" y="30" font-family="{SANS}" font-size="17" fill="{MUTED}">{escape(label)}</text>'
            f'<text x="20" y="66" font-family="{SANS}" font-size="36" font-weight="700" fill="{TEXT}">{escape(value)}</text>'
            f'<text x="20" y="86" font-family="{MONO}" font-size="12.5" fill="{MUTED}">{escape(sub)}</text></g>'
        )
    y = 84 + 2 * tile_h + gap + 58

    mix = [("Commits", s["commits"]), ("Pull requests", s["prs"]), ("Issues", s["issues"]), ("Reviews", s["reviews"])]
    body.append(f'<text x="{P}" y="{y}" font-family="{SANS}" font-size="20" font-weight="600" fill="{TEXT}">Contribution mix</text>')
    body.append(segmented_bar(P, y + 18, W - 2 * P, 14, mix, "clipMix"))
    y += 18 + 14 + 28 + 54

    body.append(
        f'<text x="{P}" y="{y}" font-family="{SANS}" font-size="20" font-weight="600" fill="{TEXT}">Repositories by primary language</text>'
    )
    if s["langs"]:
        body.append(segmented_bar(P, y + 18, W - 2 * P, 14, s["langs"], "clipLang"))
        y += 18 + 14 + 28
    else:
        body.append(f'<text x="{P}" y="{y+40}" font-family="{SANS}" font-size="18" fill="{MUTED}">No public repositories with a detected language yet.</text>')
        y += 40
    body.append(
        f'<text x="{P}" y="{y+38}" font-family="{SANS}" font-size="15" fill="{MUTED}">'
        f"Share of repositories by primary language. It is not a measure of proficiency.</text>"
    )
    H = y + 38 + 28

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="t d">
  <title id="t">GitHub activity for {escape(login)}</title>
  <desc id="d">{s['contributions']} contributions in the last 12 months, including {s['commits']} commits and {s['prs']} pull requests. {s['repos']} public repositories, {s['stars']} stars earned, longest streak {days(s['longest'])}.</desc>
  <rect width="{W}" height="{H}" rx="16" fill="{BG}"/>
  <rect x="{P}" y="28" width="4" height="28" rx="2" fill="{TEAL}"/>
  <text x="{P+16}" y="50" font-family="{SANS}" font-size="26" font-weight="600" fill="{TEXT}">GitHub activity</text>
  <text x="{W-P}" y="42" text-anchor="end" font-family="{SANS}" font-size="16" fill="{MUTED}">Public activity, last 12 months</text>
  <text x="{W-P}" y="62" text-anchor="end" font-family="{MONO}" font-size="12.5" fill="{MUTED}">updated {today}</text>
  {''.join(body)}
  <rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="15.5" fill="none" stroke="{BORDER}"/>
</svg>
"""


def wrap_snake(path):
    """Place the contribution snake on the same dark panel as the dashboard. Skips quietly if the format is unexpected."""
    if not os.path.exists(path):
        print(f"snake file not found, skipping panel: {path}")
        return
    svg = open(path, encoding="utf-8").read()
    vb = re.search(r'viewBox="\s*(-?[\d.]+)[ ,]+(-?[\d.]+)[ ,]+([\d.]+)[ ,]+([\d.]+)\s*"', svg)
    tag = re.search(r"<svg\b[^>]*>", svg)
    end = svg.rfind("</svg>")
    if not (vb and tag and end != -1) or "data-panel" in tag.group(0):
        print("snake svg not wrapped (unexpected format or already wrapped)")
        return
    x, y, w, h = (float(v) for v in vb.groups())
    background = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="{BG}"/>'
    border = (
        f'<rect x="{x + 0.5}" y="{y + 0.5}" width="{w - 1}" height="{h - 1}" rx="15.5" '
        f'fill="none" stroke="{BORDER}"/>'
    )
    open_tag = tag.group(0).replace("<svg", '<svg data-panel="1"', 1)
    svg = svg[: tag.start()] + open_tag + background + svg[tag.end(): end] + border + svg[end:]
    open(path, "w", encoding="utf-8").write(svg)
    print(f"snake panel applied: {path}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", required=True)
    ap.add_argument("--dashboard", required=True, help="output path for the dashboard SVG")
    ap.add_argument("--snake", help="path of an existing snake SVG to place on a dark panel")
    ap.add_argument("--input", help="offline mode: read a saved GraphQL 'user' JSON instead of calling the API")
    args = ap.parse_args()

    if args.input:
        user = json.load(open(args.input))
    else:
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            sys.exit("GITHUB_TOKEN is not set")
        user = fetch(token, args.user)

    stats = summarise(user)
    os.makedirs(os.path.dirname(args.dashboard) or ".", exist_ok=True)
    with open(args.dashboard, "w", encoding="utf-8") as f:
        f.write(render(args.user, stats))
    print("dashboard written:", args.dashboard, {k: v for k, v in stats.items() if k != "langs"})
    if args.snake:
        wrap_snake(args.snake)


if __name__ == "__main__":
    main()
