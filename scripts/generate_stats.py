import json
import math
import os
import sys
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "akmal-gyat")
DISPLAY_NAME = "Muhammad Wafa Akmal"
OUT_DIR = Path("assets")

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
      nodes {
        name
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node {
              name
              color
            }
          }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
      totalPullRequestContributions
      totalIssueContributions
      totalRepositoriesWithContributedCommits
    }
    pullRequests(first: 1) {
      totalCount
    }
    issues(first: 1) {
      totalCount
    }
  }
}
"""

# Exclude huge generated/IDE repo dumps? No, keep exact GitHub data by default,
# but handle missing colors gracefully.
EXCLUDED_LANGS = {"Makefile", "Batchfile", "Shell", "Hack"}


def fetch_graphql_data(token: str) -> dict:
    payload = json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": USERNAME}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": f"{USERNAME}-readme-stats",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def compute_rank(stars: int, commits: int, prs: int, issues: int, repos: int) -> tuple[str, float]:
    # Lightweight scoring similar in spirit to github-readme-stats
    score = (
        stars * 4.0
        + commits * 0.25
        + prs * 3.0
        + issues * 1.0
        + repos * 0.5
    )
    if score >= 400:
        return "S", 0.96
    if score >= 250:
        return "A+", 0.88
    if score >= 160:
        return "A", 0.80
    if score >= 100:
        return "A-", 0.72
    if score >= 60:
        return "B+", 0.62
    if score >= 30:
        return "B", 0.50
    if score >= 15:
        return "B-", 0.38
    return "C", 0.25


def esc(text: str) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def render_stats_svg(stats: dict) -> str:
    stars = stats["stars"]
    commits = stats["commits"]
    prs = stats["prs"]
    issues = stats["issues"]
    contributed = stats["contributed"]
    grade, progress = compute_rank(stars, commits, prs, issues, stats["repos"])

    r = 40
    circ = 2 * math.pi * r
    dash_offset = circ * (1 - progress)

    rows = [
        ("Total Stars Earned:", stars,
         '<path d="M8 .25a.75.75 0 0 1 .673.418l1.882 3.815 4.21.612a.75.75 0 0 1 .416 1.279l-3.046 2.97.719 4.192a.751.751 0 0 1-1.088.791L8 12.347l-3.766 1.98a.75.75 0 0 1-1.088-.79l.72-4.194L.818 6.374a.75.75 0 0 1 .416-1.28l4.21-.611L7.327.668A.75.75 0 0 1 8 .25Z"/>'),
        ("Total Commits (last year):", commits,
         '<path d="M1.643 3.143.427 1.927A.25.25 0 0 0 0 2.104V5.75c0 .138.112.25.25.25h3.646a.25.25 0 0 0 .177-.427L2.715 4.215a6.5 6.5 0 1 1-1.18 4.458.75.75 0 1 0-1.493.154 8.001 8.001 0 1 0 1.6-5.684ZM7.75 4a.75.75 0 0 1 .75.75v2.992l2.028.812a.75.75 0 0 1-.557 1.392l-2.5-1A.751.751 0 0 1 7 8.25v-3.5A.75.75 0 0 1 7.75 4Z"/>'),
        ("Total PRs:", prs,
         '<path d="M1.5 3.25a2.25 2.25 0 1 1 3 2.122v5.256a2.251 2.251 0 1 1-1.5 0V5.372A2.25 2.25 0 0 1 1.5 3.25Zm5.677-.177L9.573.677A.25.25 0 0 1 10 .854V2.5h1A2.5 2.5 0 0 1 13.5 5v5.628a2.251 2.251 0 1 1-1.5 0V5a1 1 0 0 0-1-1h-1v1.646a.25.25 0 0 1-.427.177L7.177 3.427a.25.25 0 0 1 0-.354ZM3.75 2.5a.75.75 0 1 0 0 1.5.75.75 0 0 0 0-1.5Zm0 9.5a.75.75 0 1 0 0 1.5.75.75 0 0 0 0-1.5Zm8.25.75a.75.75 0 1 0 1.5 0 .75.75 0 0 0-1.5 0Z"/>'),
        ("Total Issues:", issues,
         '<path d="M8 9.5a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3Z"/><path d="M8 0a8 8 0 1 1 0 16A8 8 0 0 1 8 0ZM1.5 8a6.5 6.5 0 1 0 13 0 6.5 6.5 0 0 0-13 0Z"/>'),
        ("Contributed to (last year):", contributed,
         '<path d="M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1-.75.75h-2.5a.75.75 0 0 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 0 1 1-1.072 1.05A2.495 2.495 0 0 1 2 11.5Zm10.5-1h-8a1 1 0 0 0-1 1v6.708A2.486 2.486 0 0 1 4.5 9h8ZM5 12.25a.25.25 0 0 1 .25-.25h3.5a.25.25 0 0 1 .25.25v3.25a.25.25 0 0 1-.4.2l-1.45-1.087a.249.249 0 0 0-.3 0L5.4 15.7a.25.25 0 0 1-.4-.2Z"/>'),
    ]

    row_svg = []
    for i, (label, val, icon_path) in enumerate(rows):
        y = 58 + i * 26
        row_svg.append(
            f'<g transform="translate(25, {y})">'
            f'<svg width="16" height="16" viewBox="0 0 16 16" fill="#38bdf8" y="-12">{icon_path}</svg>'
            f'<text x="25" y="0" class="stat">{esc(label)}</text>'
            f'<text x="225" y="0" class="stat bold">{val:,}</text>'
            f'</g>'
        )

    return f'''<svg width="467" height="195" viewBox="0 0 467 195" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{esc(DISPLAY_NAME)} GitHub Stats">
  <style>
    .header {{ font: 600 17px 'Segoe UI', Ubuntu, Sans-Serif; fill: #60a5fa; }}
    .stat {{ font: 500 13.5px 'Segoe UI', Ubuntu, 'Helvetica Neue', Sans-Serif; fill: #cbd5e1; }}
    .bold {{ font-weight: 700; fill: #e2e8f0; }}
    .rank-text {{ font: 800 24px 'Segoe UI', Ubuntu, Sans-Serif; fill: #e2e8f0; }}
  </style>
  <rect x="0.5" y="0.5" rx="6" height="194" width="466" fill="#0f172a" stroke="#1e3a5f" stroke-opacity="1"/>
  <text x="25" y="34" class="header">{esc(DISPLAY_NAME)}'s GitHub Stats</text>
  {"".join(row_svg)}
  <g transform="translate(390, 108)">
    <circle cx="0" cy="0" r="{r}" fill="none" stroke="#1e3a5f" stroke-width="6"/>
    <circle cx="0" cy="0" r="{r}" fill="none" stroke="#38bdf8" stroke-width="6"
      stroke-linecap="round" stroke-dasharray="{circ:.2f}" stroke-dashoffset="{dash_offset:.2f}"
      transform="rotate(-90)"/>
    <text x="0" y="2" dominant-baseline="central" text-anchor="middle" class="rank-text">{esc(grade)}</text>
  </g>
</svg>
'''


def render_langs_svg(langs: list[tuple[str, int, str]]) -> str:
    total = sum(size for _, size, _ in langs) or 1
    top = langs[:8]
    bar_width = 300
    bar_x = 25
    bar_y = 52

    # Build horizontal progress bar segments
    cur_x = bar_x
    rects = []
    for name, size, color in top:
        w = (size / total) * bar_width
        rects.append(
            f'<rect x="{cur_x:.2f}" y="{bar_y}" width="{w:.2f}" height="10" fill="{color}"/>'
        )
        cur_x += w

    # 2-column legend
    legend = []
    for idx, (name, size, color) in enumerate(top):
        col = idx % 2
        row = idx // 2
        lx = 25 + col * 155
        ly = 86 + row * 26
        pct = (size / total) * 100
        legend.append(
            f'<g transform="translate({lx}, {ly})">'
            f'<circle cx="5" cy="-4" r="5" fill="{color}"/>'
            f'<text x="16" y="0" class="lang-name">{esc(name)} <tspan class="lang-pct">{pct:.2f}%</tspan></text>'
            f'</g>'
        )

    return f'''<svg width="350" height="195" viewBox="0 0 350 195" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Most Used Languages">
  <style>
    .header {{ font: 600 17px 'Segoe UI', Ubuntu, Sans-Serif; fill: #60a5fa; }}
    .lang-name {{ font: 500 12px 'Segoe UI', Ubuntu, 'Helvetica Neue', Sans-Serif; fill: #cbd5e1; }}
    .lang-pct {{ fill: #94a3b8; font-weight: 400; }}
  </style>
  <defs>
    <clipPath id="bar-clip">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_width}" height="10" rx="5"/>
    </clipPath>
  </defs>
  <rect x="0.5" y="0.5" rx="6" height="194" width="349" fill="#0f172a" stroke="#1e3a5f" stroke-opacity="1"/>
  <text x="25" y="34" class="header">Most Used Languages</text>
  <g clip-path="url(#bar-clip)">
    <rect x="{bar_x}" y="{bar_y}" width="{bar_width}" height="10" fill="#1e293b"/>
    {"".join(rects)}
  </g>
  {"".join(legend)}
</svg>
'''


def main() -> None:
    if len(sys.argv) >= 3 and sys.argv[1] == "--input":
        data = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8-sig"))
    else:
        token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        if not token:
            print("Error: GITHUB_TOKEN not set and no --input file provided.", file=sys.stderr)
            sys.exit(1)
        data = fetch_graphql_data(token)

    user = data["data"]["user"]
    repos = user["repositories"]["nodes"]
    contrib = user["contributionsCollection"]

    total_stars = sum(r.get("stargazerCount", 0) for r in repos)
    total_commits = (
        contrib.get("totalCommitContributions", 0)
        + contrib.get("restrictedContributionsCount", 0)
    )
    total_prs = user["pullRequests"]["totalCount"]
    total_issues = user["issues"]["totalCount"]
    contributed_to = contrib.get("totalRepositoriesWithContributedCommits", 0)

    lang_totals: dict[str, tuple[int, str]] = {}
    for repo in repos:
        edges = repo.get("languages", {}).get("edges", [])
        for edge in edges:
            size = edge["size"]
            node = edge["node"]
            name = node["name"]
            color = node.get("color") or "#60a5fa"
            if name in EXCLUDED_LANGS:
                continue
            prev_size, _ = lang_totals.get(name, (0, color))
            lang_totals[name] = (prev_size + size, color)

    sorted_langs = sorted(
        [(name, size, color) for name, (size, color) in lang_totals.items()],
        key=lambda x: x[1],
        reverse=True,
    )

    stats = {
        "stars": total_stars,
        "commits": total_commits,
        "prs": total_prs,
        "issues": total_issues,
        "contributed": contributed_to,
        "repos": user["repositories"]["totalCount"],
    }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "github-stats.svg").write_text(render_stats_svg(stats), encoding="utf-8")
    (OUT_DIR / "top-langs.svg").write_text(render_langs_svg(sorted_langs), encoding="utf-8")
    print(f"Generated stats SVGs: {stats}, top langs: {[(n, s) for n, s, _ in sorted_langs[:8]]}")


if __name__ == "__main__":
    main()
