#!/usr/bin/env python3
"""Generate self-hosted GitHub profile statistics SVGs using the GitHub API."""
import json
import os
import urllib.error
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone
from xml.sax.saxutils import escape

USERNAME = "shreyaskamble10"
TOKEN = os.environ.get("GITHUB_TOKEN", "")
HEADERS = {
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
    "User-Agent": "github-profile-stats-generator",
}
if TOKEN:
    HEADERS["Authorization"] = f"Bearer {TOKEN}"

def api(path):
    request = urllib.request.Request("https://api.github.com" + path, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)

def get_all_repositories():
    repos = []
    page = 1
    while True:
        batch = api(f"/users/{USERNAME}/repos?type=owner&per_page=100&page={page}")
        if not batch:
            break
        repos.extend(repo for repo in batch if not repo.get("fork", False))
        if len(batch) < 100:
            break
        page += 1
    return repos

def svg_start(width, height, title):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{escape(title)}">
<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#1a1b27"/><stop offset="100%" stop-color="#24283b"/></linearGradient></defs>
<rect width="100%" height="100%" rx="12" fill="url(#bg)" stroke="#414868"/>
<style>text{{font-family:Segoe UI,Arial,sans-serif}} .title{{fill:#7aa2f7;font-size:18px;font-weight:700}} .label{{fill:#a9b1d6;font-size:13px}} .value{{fill:#c0caf5;font-size:23px;font-weight:700}}</style>'''

def write_stats(user, repos):
    stars = sum(repo.get("stargazers_count", 0) for repo in repos)
    forks = sum(repo.get("forks_count", 0) for repo in repos)
    stats = [
        ("Public repositories", user.get("public_repos", 0)),
        ("Followers", user.get("followers", 0)),
        ("Total stars", stars),
        ("Total forks", forks),
    ]
    svg = [svg_start(495, 190, "GitHub statistics")]
    svg.append('<text x="25" y="34" class="title">GitHub Statistics</text>')
    positions = [(28, 83), (265, 83), (28, 151), (265, 151)]
    for (label, value), (x, y) in zip(stats, positions):
        svg.append(f'<text x="{x}" y="{y}" class="value">{value:,}</text>')
        svg.append(f'<text x="{x}" y="{y + 19}" class="label">{escape(label)}</text>')
    svg.append(f'<text x="470" y="178" text-anchor="end" fill="#565f89" font-size="9">Updated {datetime.now(timezone.utc).strftime("%Y-%m-%d")}</text>')
    svg.append("</svg>")
    os.makedirs("assets", exist_ok=True)
    with open("assets/github-stats.svg", "w", encoding="utf-8") as file:
        file.write("\n".join(svg))

def write_languages(repos):
    totals = defaultdict(int)
    for repo in repos:
        try:
            languages = api(f"/repos/{USERNAME}/{repo['name']}/languages")
            for language, byte_count in languages.items():
                totals[language] += byte_count
        except (urllib.error.HTTPError, urllib.error.URLError) as error:
            print(f"Skipping language data for {repo['name']}: {error}")
    ranked = sorted(totals.items(), key=lambda item: item[1], reverse=True)[:8]
    total_bytes = sum(value for _, value in ranked)
    palette = ["#7aa2f7", "#9ece6a", "#e0af68", "#bb9af7", "#f7768e", "#7dcfff", "#c0caf5", "#ff9e64"]
    svg = [svg_start(495, 250, "Most used programming languages")]
    svg.append('<text x="25" y="34" class="title">Most Used Languages</text>')
    if not ranked or total_bytes == 0:
        svg.append('<text x="25" y="85" class="label">No language data available yet.</text>')
    else:
        x, y, bar_width = 25, 57, 445
        current_x = x
        for index, (language, value) in enumerate(ranked):
            segment = bar_width * value / total_bytes
            svg.append(f'<rect x="{current_x:.2f}" y="{y}" width="{max(segment, 1):.2f}" height="10" rx="3" fill="{palette[index % len(palette)]}"/>')
            current_x += segment
        for index, (language, value) in enumerate(ranked):
            column = index % 2
            row = index // 2
            lx = 28 + column * 230
            ly = 98 + row * 35
            percent = value / total_bytes * 100
            svg.append(f'<circle cx="{lx}" cy="{ly - 4}" r="5" fill="{palette[index % len(palette)]}"/>')
            svg.append(f'<text x="{lx + 13}" y="{ly}" class="label">{escape(language)}</text>')
            svg.append(f'<text x="{lx + 205}" y="{ly}" text-anchor="end" class="label">{percent:.1f}%</text>')
    svg.append("</svg>")
    with open("assets/top-languages.svg", "w", encoding="utf-8") as file:
        file.write("\n".join(svg))

def main():
    user = api(f"/users/{USERNAME}")
    repos = get_all_repositories()
    write_stats(user, repos)
    write_languages(repos)
    print(f"Generated profile cards from {len(repos)} non-fork public repositories.")

if __name__ == "__main__":
    main()
