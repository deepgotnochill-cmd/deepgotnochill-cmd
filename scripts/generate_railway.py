#!/usr/bin/env python3
import json
import math
import os
import re
import urllib.request
from datetime import datetime, timezone
from html import escape

USERNAME = os.environ.get("GITHUB_ACTOR", "deepgotnochill-cmd")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUTPUT_SVG = os.path.join("assets", "railway-3d.svg")
README_PATH = "README.md"

PRIORITY_REPOS = [
    "Revlyth",
    "BahiAtlas",
    "32BASED-Water-Leak-Detection-System",
    "hand-frame-ar-studio",
    "AquaNova",
    "Navigith",
    "AirDrawAI",
    "Portfolio",
    "the-woods-within",
    "cpp-practice",
    "cs50-python",
]

LANG_COLORS = {
    "TypeScript": "#3178c6",
    "Python": "#3572A5",
    "C++": "#f34b7d",
    "C": "#555555",
    "JavaScript": "#f1e05a",
    "C#": "#178600",
    "HTML": "#e34c26",
    "CSS": "#563d7c",
    "Jupyter Notebook": "#DA5B0B",
    "Shell": "#89e051",
}


def github_get(url: str):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-railway-generator",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        print(f"[warn] GitHub API fallback for {url}: {exc}")
        return None


def get_commit_count(owner: str, repo: str) -> int:
    url = f"https://api.github.com/repos/{owner}/{repo}/commits?per_page=1"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-railway-generator",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            link = resp.headers.get("Link", "")
            m = re.search(r'page=(\d+)>; rel="last"', link)
            if m:
                return int(m.group(1))
            data = json.loads(resp.read().decode("utf-8"))
            return len(data) if isinstance(data, list) else 1
    except Exception:
        return 1


def fetch_repos():
    raw = github_get(
        f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner&sort=pushed"
    )
    if not raw or not isinstance(raw, list):
        return [
            {"name": "Revlyth", "language": "TypeScript", "size": 420, "stars": 1, "forks": 0, "commits": 48, "url": f"https://github.com/{USERNAME}/Revlyth"},
            {"name": "BahiAtlas", "language": "TypeScript", "size": 360, "stars": 1, "forks": 0, "commits": 35, "url": f"https://github.com/{USERNAME}/BahiAtlas"},
            {"name": "Portfolio", "language": "TypeScript", "size": 310, "stars": 1, "forks": 0, "commits": 30, "url": f"https://github.com/{USERNAME}/Portfolio"},
        ]

    repos = []
    for r in raw:
        if r.get("fork") or r.get("name", "").lower() == USERNAME.lower():
            continue
        name = r["name"]
        commits = get_commit_count(USERNAME, name)
        repos.append(
            {
                "name": name,
                "language": r.get("language") or "Python",
                "size": max(int(r.get("size", 20)), 10),
                "stars": int(r.get("stargazers_count", 0)),
                "forks": int(r.get("forks_count", 0)),
                "commits": commits,
                "url": r.get("html_url", f"https://github.com/{USERNAME}/{name}"),
            }
        )

    def sort_key(item):
        try:
            idx = PRIORITY_REPOS.index(item["name"])
        except ValueError:
            idx = 999
        return (idx, -item["commits"], -item["size"])

    repos.sort(key=sort_key)
    return repos


def build_ellipse_keyframes(cx: float, cy: float, rx: float, ry: float, steps: int, phase_step: int):
    trans_vals = []
    rot_vals = []
    key_times = []
    prev_deg = None

    for s in range(steps + 1):
        idx = (s + phase_step) % steps
        theta = (2.0 * math.pi * idx) / steps
        x = cx + rx * math.cos(theta)
        y = cy + ry * math.sin(theta)

        dx = -rx * math.sin(theta)
        dy = ry * math.cos(theta)
        deg = math.degrees(math.atan2(dy, dx))

        if prev_deg is not None:
            while deg - prev_deg > 180.0:
                deg -= 360.0
            while deg - prev_deg < -180.0:
                deg += 360.0
        prev_deg = deg

        trans_vals.append(f"{x:.1f},{y:.1f}")
        rot_vals.append(f"{deg:.1f}")
        key_times.append(f"{s / steps:.4f}")

    return ";".join(trans_vals), ";".join(rot_vals), ";".join(key_times)


def render_tree(x: float, y: float, scale: float = 1.0) -> str:
    return f"""
    <g transform="translate({x:.1f},{y:.1f}) scale({scale:.2f})">
      <ellipse cx="0" cy="6" rx="10" ry="5" fill="#05080d" opacity="0.55"/>
      <rect x="-2" y="-4" width="4" height="10" fill="#5c4033"/>
      <polygon points="0,-24 -11,-6 11,-6" fill="#134e4a"/>
      <polygon points="0,-24 0,-6 11,-6" fill="#0f766e"/>
      <polygon points="0,-32 -8,-16 8,-16" fill="#14b8a6"/>
      <polygon points="0,-32 0,-16 8,-16" fill="#2dd4bf"/>
    </g>"""


def render_lamp(x: float, y: float) -> str:
    return f"""
    <g transform="translate({x:.1f},{y:.1f})">
      <ellipse cx="0" cy="4" rx="14" ry="7" fill="url(#lampGlow)"/>
      <line x1="0" y1="3" x2="0" y2="-18" stroke="#64748b" stroke-width="2"/>
      <circle cx="0" cy="-19" r="3" fill="#fde047"/>
    </g>"""


def generate_svg(repos):
    W, H = 840, 540
    cx, cy = 420.0, 286.0
    rx, ry = 252.0, 126.0
    steps = 72
    loop_dur = "30s"

    train_repos = repos[:8]
    step_spacing = max(4, steps // (len(train_repos) + 2))

    total_repos = len(repos)
    total_stars = sum(r["stars"] for r in repos)
    total_forks = sum(r["forks"] for r in repos)
    total_commits = sum(r["commits"] for r in repos)
    total_kb = sum(r["size"] for r in repos)
    now_str = datetime.now(timezone.utc).strftime("%d %b %Y %H:%M UTC")

    grid_lines = []
    for i in range(-6, 7):
        t = i / 6.0
        x1, y1 = 420 + t * 350, 96 + abs(t) * 190
        x2, y2 = 420 + t * 350 - (350 - abs(t) * 350), 286 + (190 - abs(t) * 190)
        grid_lines.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#1e293b" stroke-width="0.8" opacity="0.65"/>'
        )
        x3, y3 = 420 + t * 350 + (350 - abs(t) * 350), 286 + (190 - abs(t) * 190)
        grid_lines.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x3:.1f}" y2="{y3:.1f}" stroke="#1e293b" stroke-width="0.8" opacity="0.65"/>'
        )

    sleepers = []
    num_ties = 68
    for k in range(num_ties):
        theta = (2.0 * math.pi * k) / num_ties
        tx = cx + rx * math.cos(theta)
        ty = cy + ry * math.sin(theta)
        dx = -rx * math.sin(theta)
        dy = ry * math.cos(theta)
        deg = math.degrees(math.atan2(dy, dx))
        sleepers.append(
            f'<rect x="-2.2" y="-11" width="4.4" height="22" rx="1" fill="#334155" '
            f'transform="translate({tx:.1f},{ty:.1f}) rotate({deg:.1f})"/>'
        )

    scenery = [
        render_tree(135, 265, 0.95),
        render_tree(165, 240, 0.80),
        render_tree(705, 265, 0.95),
        render_tree(675, 315, 0.85),
        render_tree(420, 128, 0.90),
        render_tree(390, 142, 0.75),
        render_tree(420, 445, 0.95),
        render_lamp(215, 200),
        render_lamp(625, 200),
        render_lamp(215, 372),
        render_lamp(625, 372),
    ]

    train_units = []
    loco_trans, loco_rot, loco_kt = build_ellipse_keyframes(cx, cy, rx, ry, steps, 0)
    train_units.append(
        f"""
    <g>
      <animateTransform attributeName="transform" type="translate" values="{loco_trans}" keyTimes="{loco_kt}" dur="{loop_dur}" repeatCount="indefinite"/>
      <g>
        <animateTransform attributeName="transform" type="rotate" values="{loco_rot}" keyTimes="{loco_kt}" dur="{loop_dur}" repeatCount="indefinite"/>
        <polygon points="24,-4 68,-18 68,18 24,4" fill="url(#headlightCone)"/>
        <rect x="-25" y="-10" width="50" height="20" rx="5" fill="#020617" opacity="0.7" transform="translate(0,4)"/>
        <rect x="-24" y="-9" width="48" height="18" rx="4" fill="#0f172a" stroke="#38bdf8" stroke-width="1.5"/>
        <rect x="-20" y="-6.5" width="38" height="13" rx="3" fill="#1e293b"/>
        <rect x="-12" y="-4.5" width="22" height="9" rx="2" fill="#38bdf8" opacity="0.85"/>
        <rect x="13" y="-5.5" width="6" height="11" rx="1.5" fill="#fde047"/>
        <circle cx="23.5" cy="-4.5" r="1.8" fill="#ffffff"/>
        <circle cx="23.5" cy="4.5" r="1.8" fill="#ffffff"/>
      </g>
      <g transform="translate(0,-23)">
        <rect x="-27" y="-9" width="54" height="15" rx="4" fill="#0f172a" stroke="#38bdf8" stroke-width="1"/>
        <text x="0" y="1.5" text-anchor="middle" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="8.5" font-weight="700" fill="#38bdf8">EXPRESS</text>
      </g>
    </g>"""
    )

    for idx, repo in enumerate(train_repos, start=1):
        phase = (steps - idx * step_spacing) % steps
        c_trans, c_rot, c_kt = build_ellipse_keyframes(cx, cy, rx, ry, steps, phase)
        lang = repo["language"]
        color = LANG_COLORS.get(lang, "#38bdf8")

        car_len = min(50, max(36, 34 + int(math.log2(max(repo["size"], 2)) * 1.6)))
        half = car_len / 2.0
        is_express_tier = repo["commits"] >= 20
        label = escape(repo["name"][:16])
        badge_w = max(48, len(label) * 5.6 + 12)

        windows = []
        num_win = 4 if car_len >= 42 else 3
        span = car_len - 12
        for w in range(num_win):
            wx = -span / 2.0 + (w * span / max(1, num_win - 1)) - 2
            windows.append(f'<rect x="{wx:.1f}" y="-6.5" width="4" height="2.2" rx="0.6" fill="#fef08a" opacity="0.9"/>')
            windows.append(f'<rect x="{wx:.1f}" y="4.3" width="4" height="2.2" rx="0.6" fill="#fef08a" opacity="0.9"/>')

        roof_detail = (
            f'<rect x="{-half + 6:.1f}" y="-3.2" width="{car_len - 12:.1f}" height="6.4" rx="1.5" fill="{color}" opacity="0.9"/>'
            if is_express_tier
            else f'<line x1="{-half + 6:.1f}" y1="0" x2="{half - 6:.1f}" y2="0" stroke="{color}" stroke-width="2.5" stroke-linecap="round"/>'
        )

        train_units.append(
            f"""
    <g>
      <animateTransform attributeName="transform" type="translate" values="{c_trans}" keyTimes="{c_kt}" dur="{loop_dur}" repeatCount="indefinite"/>
      <g>
        <animateTransform attributeName="transform" type="rotate" values="{c_rot}" keyTimes="{c_kt}" dur="{loop_dur}" repeatCount="indefinite"/>
        <line x1="{half:.1f}" y1="0" x2="{half + 6:.1f}" y2="0" stroke="#64748b" stroke-width="2"/>
        <rect x="{-half:.1f}" y="-8.5" width="{car_len:.1f}" height="17" rx="3.5" fill="#020617" opacity="0.65" transform="translate(0,3.5)"/>
        <rect x="{-half:.1f}" y="-8" width="{car_len:.1f}" height="16" rx="3" fill="#161b22" stroke="{color}" stroke-width="1.3"/>
        <rect x="{-half + 3:.1f}" y="-5" width="{car_len - 6:.1f}" height="10" rx="2" fill="#0d1117"/>
        {roof_detail}
        {''.join(windows)}
      </g>
      <g transform="translate(0,-21)">
        <rect x="{-badge_w / 2:.1f}" y="-8.5" width="{badge_w:.1f}" height="14" rx="4" fill="#0d1117" fill-opacity="0.92" stroke="{color}" stroke-width="0.9"/>
        <text x="0" y="1.5" text-anchor="middle" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="8" font-weight="600" fill="#e6edf3">{label}</text>
      </g>
    </g>"""
        )

    used_langs = []
    for r in repos:
        if r["language"] not in used_langs:
            used_langs.append(r["language"])
    legend_items = []
    lx = 24
    for lang in used_langs[:6]:
        col = LANG_COLORS.get(lang, "#38bdf8")
        legend_items.append(
            f'<circle cx="{lx}" cy="516" r="4" fill="{col}"/>'
            f'<text x="{lx + 9}" y="519.5" font-family="ui-sans-serif,system-ui,sans-serif" font-size="10.5" fill="#8b949e">{escape(lang)}</text>'
        )
        lx += len(lang) * 6.5 + 24

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Living 3D Circular Railway of {escape(USERNAME)}">
  <defs>
    <radialGradient id="bgGlow" cx="50%" cy="52%" r="55%">
      <stop offset="0%" stop-color="#0f293a" stop-opacity="0.55"/>
      <stop offset="100%" stop-color="#0d1117" stop-opacity="1"/>
    </radialGradient>
    <radialGradient id="hubPulse" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#38bdf8" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="lampGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fde047" stop-opacity="0.35"/>
      <stop offset="100%" stop-color="#fde047" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="headlightCone" x1="0%" y1="50%" x2="100%" y2="50%">
      <stop offset="0%" stop-color="#fef08a" stop-opacity="0.65"/>
      <stop offset="100%" stop-color="#fef08a" stop-opacity="0"/>
    </linearGradient>
  </defs>

  <rect width="{W}" height="{H}" rx="14" fill="#0d1117" stroke="#30363d" stroke-width="1.2"/>
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="13" fill="url(#bgGlow)"/>

  <polygon points="65,286 420,476 420,492 65,302" fill="#090d13" stroke="#1e293b" stroke-width="1"/>
  <polygon points="775,286 420,476 420,492 775,302" fill="#111827" stroke="#1e293b" stroke-width="1"/>
  <polygon points="420,96 775,286 420,476 65,286" fill="#0f172a" stroke="#334155" stroke-width="1.2"/>

  <g>{''.join(grid_lines)}</g>

  <g transform="translate({cx:.0f},{cy:.0f})">
    <ellipse cx="0" cy="4" rx="68" ry="34" fill="url(#hubPulse)">
      <animate attributeName="rx" values="60;76;60" dur="4s" repeatCount="indefinite"/>
      <animate attributeName="ry" values="30;38;30" dur="4s" repeatCount="indefinite"/>
    </ellipse>
    <polygon points="0,-16 32,0 0,16 -32,0" fill="#1e293b" stroke="#38bdf8" stroke-width="1"/>
    <polygon points="-32,0 0,16 0,30 -32,14" fill="#0f172a" stroke="#1e293b" stroke-width="0.8"/>
    <polygon points="32,0 0,16 0,30 32,14" fill="#172033" stroke="#1e293b" stroke-width="0.8"/>
    <polygon points="0,-42 14,-34 0,-26 -14,-34" fill="#38bdf8"/>
    <polygon points="-14,-34 0,-26 0,-4 -14,-12" fill="#0284c7"/>
    <polygon points="14,-34 0,-26 0,-4 14,-12" fill="#0369a1"/>
    <circle cx="0" cy="-47" r="3" fill="#f97316">
      <animate attributeName="opacity" values="1;0.25;1" dur="1.8s" repeatCount="indefinite"/>
    </circle>
    <text x="0" y="42" text-anchor="middle" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="8.5" letter-spacing="1" fill="#7dd3fc">DU x IITG CORE</text>
  </g>

  <ellipse cx="{cx:.0f}" cy="{cy + 3:.0f}" rx="{rx + 14:.0f}" ry="{ry + 7:.0f}" fill="none" stroke="#090d13" stroke-width="26"/>
  <ellipse cx="{cx:.0f}" cy="{cy:.0f}" rx="{rx:.0f}" ry="{ry:.0f}" fill="none" stroke="#1e293b" stroke-width="26"/>
  <ellipse cx="{cx:.0f}" cy="{cy:.0f}" rx="{rx:.0f}" ry="{ry:.0f}" fill="none" stroke="#283548" stroke-width="20" stroke-dasharray="3 3"/>

  <g>{''.join(sleepers)}</g>

  <ellipse cx="{cx:.0f}" cy="{cy:.0f}" rx="{rx + 6:.0f}" ry="{ry + 3:.0f}" fill="none" stroke="#94a3b8" stroke-width="1.6"/>
  <ellipse cx="{cx:.0f}" cy="{cy:.0f}" rx="{rx - 6:.0f}" ry="{ry - 3:.0f}" fill="none" stroke="#94a3b8" stroke-width="1.6"/>
  <ellipse cx="{cx:.0f}" cy="{cy - 0.7:.1f}" rx="{rx + 6:.0f}" ry="{ry + 3:.0f}" fill="none" stroke="#e2e8f0" stroke-width="0.6" opacity="0.7"/>

  <g>{''.join(scenery)}</g>
  <g>{''.join(train_units)}</g>

  <text x="24" y="34" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="14" font-weight="700" fill="#f0f6fc">@{escape(USERNAME)}</text>
  <text x="24" y="53" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="10.5" fill="#8b949e">{total_repos} repos • {total_stars} stars • {total_forks} forks • {total_commits} commits • {len(train_repos)} cars • {total_kb:,} KB</text>

  <text x="{W - 24}" y="34" text-anchor="end" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="10.5" fill="#8b949e">{now_str}</text>
  <text x="{W - 24}" y="51" text-anchor="end" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="9.5" fill="#38bdf8">CIRCULAR LINE • LIVE SYNC</text>

  <g>{''.join(legend_items)}</g>
  <text x="{W - 24}" y="519.5" text-anchor="end" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="9.5" fill="#6e7681">Length = KB • Deck = Commits • Color = Language</text>
</svg>
"""

    os.makedirs(os.path.dirname(OUTPUT_SVG), exist_ok=True)
    with open(OUTPUT_SVG, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"[ok] Generated {OUTPUT_SVG} with {len(train_repos)} carriages.")


def update_readme_links(repos):
    if not os.path.exists(README_PATH):
        return
    with open(README_PATH, "r", encoding="utf-8") as f:
        content = f.read()

    links = " ·\n  ".join(
        f'<a href="{escape(r["url"])}">{escape(r["name"])}</a>' for r in repos[:12]
    )
    block = f"<!-- RAILWAY-REPOS:START -->\n<p align=\"center\">\n  {links}\n</p>\n<!-- RAILWAY-REPOS:END -->"

    updated = re.sub(
        r"<!-- RAILWAY-REPOS:START -->.*?<!-- RAILWAY-REPOS:END -->",
        block,
        content,
        flags=re.DOTALL,
    )
    with open(README_PATH, "w", encoding="utf-8") as f:
        f.write(updated)
    print("[ok] Updated README repository links.")


if __name__ == "__main__":
    repositories = fetch_repos()
    generate_svg(repositories)
    update_readme_links(repositories)