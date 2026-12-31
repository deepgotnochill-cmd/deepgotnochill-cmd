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
    "the-mask-within",
    "triforge-navapur-aic2026",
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
    "C": "#8b949e",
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
        # keep the last good picture instead of publishing placeholder numbers
        raise SystemExit("GitHub API unavailable; keeping the existing railway.")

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


SHORT = {"32BASED-Water-Leak-Detection-System": "AquaNova", "hand-frame-ar-studio": "HandFrameAR",
         "the-mask-within": "MaskWithin", "triforge-navapur-aic2026": "TriForge",
         "c-programming-practice-iitg": "C-Lab", "cpp-practice": "C++ Lab", "cs50-python": "CS50"}

W, H = 900, 640
CX, CY, R, K = 450.0, 372.0, 350.0, 0.5
N, DUR = 60, 30
MONO = "ui-monospace,SFMono-Regular,Menlo,monospace"


def P(x, y, z=0.0):
    return CX + x, CY + y * K - z


def path(*polys):
    return " ".join("M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in p) + " Z" for p in polys)


def anim(attr, values, extra=""):
    return f'<animate attributeName="{attr}" values="{";".join(values)}" dur="{DUR}s" repeatCount="indefinite" {extra}/>'


def moving_path(frames, style):
    return f'<path d="{frames[0]}" {style}>{anim("d", frames)}</path>'


def shade(color, f):
    return "#" + "".join(f"{min(255, int(int(color[i:i+2], 16) * f)):02x}" for i in (1, 3, 5))


def car(theta0, color, length, loco=False):
    """A true 3D box following the circle: only the faces turned to the viewer are drawn."""
    half, wid, z0, z1 = length / 2, 15.0, 5.0, 31.0 if loco else 27.0
    frames = {k: [] for k in ("shadow", "beam", "side", "end", "top", "stripe", "win")}
    for s in range(N + 1):
        th = theta0 + 2 * math.pi * s / N
        c, sn = math.cos(th), math.sin(th)

        def q(along, across, z):
            return P(R * c - sn * along + c * across, R * sn + c * along + sn * across, z)

        side = wid if sn >= 0 else -wid
        end = half if c >= 0 else -half
        nose = 16 if loco and c >= 0 else 0
        frames["shadow"].append(path([q(-half, -wid - 4, 0), q(half, -wid - 4, 0), q(half, wid + 4, 0), q(-half, wid + 4, 0)]))
        frames["beam"].append(path([q(half, -6, 4), q(half + 120, -38, 0), q(half + 120, 38, 0), q(half, 6, 4)]))
        frames["side"].append(path([q(-half, side, z0), q(half, side, z0), q(half, side, z1), q(-half, side, z1)]))
        frames["end"].append(path([q(end, -wid, z0), q(end, wid, z0), q(end + nose * .2, wid * .7, z1 - (8 if loco else 0)), q(end + nose * .2, -wid * .7, z1 - (8 if loco else 0))]))
        frames["top"].append(path([q(-half, -wid, z1), q(half, -wid, z1), q(half, wid, z1), q(-half, wid, z1)]))
        frames["stripe"].append(path([q(-half + 7, -4, z1), q(half - 7, -4, z1), q(half - 7, 4, z1), q(-half + 7, 4, z1)]))
        wins, count, step = [], 4, (length - 10) / 4
        for i in range(count):
            a = -half + 6 + i * step
            wins.append([q(a, side, z0 + 10), q(a + step * .62, side, z0 + 10), q(a + step * .62, side, z1 - 5), q(a, side, z1 - 5)])
        frames["win"].append(path(*wins))

    body = "#e8eef4" if loco else color
    out = moving_path(frames["shadow"], 'fill="#000" opacity="0.45"')
    if loco:
        out += moving_path(frames["beam"], 'fill="#ffe7a3" opacity="0.16"')
    out += moving_path(frames["side"], f'fill="{shade(body, .55)}" stroke="{body}" stroke-width="0.8" stroke-linejoin="round"')
    out += moving_path(frames["end"], f'fill="{shade(body, .38)}" stroke="{body}" stroke-width="0.8" stroke-linejoin="round"')
    out += moving_path(frames["top"], f'fill="{shade(body, .85)}" stroke="#f5f8fc" stroke-width="0.7" stroke-linejoin="round"')
    out += moving_path(frames["stripe"], f'fill="{"#ff5d3e" if loco else shade(color, .5)}"')
    out += moving_path(frames["win"], 'fill="#ffe7a3"')
    return out


def label(theta0, text, color, lift):
    pos = []
    for s in range(N + 1):
        th = theta0 + 2 * math.pi * s / N
        x, y = P(R * math.cos(th), R * math.sin(th), 27)
        pos.append(f"{x:.1f},{y:.1f}")
    w = len(text) * 5.4 + 12
    return (f'<g transform="translate({pos[0]})">'
            f'<animateTransform attributeName="transform" type="translate" values="{";".join(pos)}" dur="{DUR}s" repeatCount="indefinite"/>'
            f'<line x1="0" y1="0" x2="0" y2="{-lift}" stroke="{color}" stroke-width="0.8" opacity="0.7"/>'
            f'<rect x="{-w/2:.1f}" y="{-lift-14}" width="{w:.1f}" height="15" rx="4" fill="#08121b" fill-opacity="0.94" stroke="{color}"/>'
            f'<text x="0" y="{-lift-3.5}" text-anchor="middle" font-family="{MONO}" font-size="9" font-weight="700" fill="#f5f8fc">{escape(text)}</text></g>')


def tower(x, y, height, color, n, beacon):
    s = 21
    def q(dx, dy, z):
        return P(x + dx, y + dy, z)
    out = (f'<path d="{path([q(-s, s, 0), q(s, s, 0), q(s, s, height), q(-s, s, height)])}" fill="{shade(color, .42)}"/>'
           f'<path d="{path([q(s, -s, 0), q(s, s, 0), q(s, s, height), q(s, -s, height)])}" fill="{shade(color, .28)}"/>'
           f'<path d="{path([q(-s, -s, height), q(s, -s, height), q(s, s, height), q(-s, s, height)])}" fill="{shade(color, .8)}" stroke="{color}"/>')
    px, py = q(-s, s, 0)
    floor = 0
    z = 9
    while z < height - 5:
        for col in range(4):
            if (col * 7 + floor * 3 + n) % 4:
                out += (f'<rect x="{px + 5 + col * 9:.1f}" y="{py - z - 3:.1f}" width="4" height="5" fill="#ffe7a3" opacity="0.85">'
                        + (f'<animate attributeName="opacity" values="0.85;0.15;0.85" dur="{3 + (col + floor) % 4}s" begin="{(n + col) % 5}s" repeatCount="indefinite"/>' if (col + floor + n) % 5 == 0 else "")
                        + "</rect>")
        z += 13
        floor += 1
    if beacon:
        bx, by = q(0, 0, height + 16)
        out += (f'<line x1="{bx:.1f}" y1="{by + 16:.1f}" x2="{bx:.1f}" y2="{by:.1f}" stroke="#a8bacb"/>'
                f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="3.5" fill="#ff5d3e"><animate attributeName="opacity" values="1;0.2;1" dur="1.6s" repeatCount="indefinite"/></circle>')
    return out


def tree(x, y):
    return (f'<g transform="translate({x},{y})"><rect x="-1.5" y="-4" width="3" height="9" fill="#4a3a30"/>'
            '<polygon points="0,-24 -10,-4 10,-4" fill="#14594f"/><polygon points="0,-33 -7,-15 7,-15" fill="#1b8577"/></g>')


def ring(r, extra, dz=0.0):
    return f'<ellipse cx="{CX}" cy="{CY - dz}" rx="{r}" ry="{r * K}" {extra}/>'


def generate_svg(repos):
    cars = repos[:12]
    col = lambda r: LANG_COLORS.get(r["language"], "#a8bacb")
    gap = 2 * math.pi * 79 / (2 * math.pi * R)  # centre-to-centre angle between coupled cars
    head = math.pi * 0.85

    stars = "".join(
        f'<circle cx="{(i * 137.5) % W:.0f}" cy="{70 + (i * 89) % 190}" r="{0.6 + (i % 3) * 0.3:.1f}" fill="#dbe7f3" opacity="0.5">'
        f'<animate attributeName="opacity" values="0.15;0.8;0.15" dur="{2 + i % 5}s" begin="{i % 4}s" repeatCount="indefinite"/></circle>'
        for i in range(60))

    sleepers = ""
    for i in range(110):
        th = 2 * math.pi * i / 110
        a = P((R - 21) * math.cos(th), (R - 21) * math.sin(th))
        b = P((R + 21) * math.cos(th), (R + 21) * math.sin(th))
        sleepers += f"M{a[0]:.1f} {a[1]:.1f}L{b[0]:.1f} {b[1]:.1f}"

    spots = [(0, -105), (-85, -80), (85, -80), (-160, -30), (160, -30), (-48, -10), (48, -10), (-110, 50), (110, 50), (0, 65), (-48, 130), (48, 130)]
    ranked = sorted(cars, key=lambda r: -r["commits"])
    placed = sorted(zip(spots, ranked, range(len(ranked))), key=lambda t: t[0][1])
    city = "".join(tower(x, y, 10 + 86 * math.sqrt(r["commits"] / max(1, ranked[0]["commits"])), col(r), i, i == 0) for (x, y), r, i in placed)

    defs_cars, labels, ids = "", "", []
    for i, r in enumerate(cars, start=1):
        th = head - i * gap
        defs_cars += f'<g id="c{i}">{car(th, col(r), 70)}</g>'
        labels += label(th, SHORT.get(r["name"], r["name"][:11]), col(r), 12 if i % 2 else 32)
        ids.append(f"c{i}")
    defs_cars += f'<g id="c0">{car(head, "#e8eef4", 70, loco=True)}</g>'
    labels += label(head, "EXPRESS", "#ff5d3e", 34)
    ids.insert(0, "c0")

    # Paint order depends on which half of the loop the train is on.
    mid = head - gap * len(cars) / 2
    near_right = [math.cos(mid + 2 * math.pi * s / N) >= 0 for s in range(N + 1)]
    def layer(order, flags):
        vals = ["inline" if f else "none" for f in flags]
        return (f'<g display="{vals[0]}">{anim("display", vals, "calcMode=\'discrete\'")}'
                + "".join(f'<use href="#{c}"/>' for c in order) + "</g>")
    # cars live in <defs> and are shown through whichever layer is active
    train = layer(ids[::-1], near_right) + layer(ids, [not f for f in near_right])

    legend, lx = "", 30
    for lang in dict.fromkeys(r["language"] for r in cars):
        legend += (f'<circle cx="{lx}" cy="614" r="4" fill="{LANG_COLORS.get(lang, "#a8bacb")}"/>'
                   f'<text x="{lx + 9}" y="617.5" font-family="{MONO}" font-size="10" fill="#a8bacb">{escape(lang)}</text>')
        lx += len(lang) * 6 + 28

    stats = "".join(
        f'<g transform="translate({W - 330 + i * 80},22)"><text font-family="{MONO}" font-size="20" font-weight="700" fill="#f5f8fc" y="18">{v}</text>'
        f'<text font-family="{MONO}" font-size="8.5" letter-spacing="1" fill="#7d92a6" y="33">{k}</text></g>'
        for i, (k, v) in enumerate([("REPOS", len(repos)), ("COMMITS", sum(r["commits"] for r in repos)),
                                    ("STARS", sum(r["stars"] for r in repos)), ("CARS", len(cars))]))

    trees = "".join(tree(x, y) for x, y in [(62, 345), (80, 420), (838, 345), (820, 420), (175, 228), (725, 228), (200, 522), (700, 522)])
    now = datetime.now(timezone.utc).strftime("%d %b %Y %H:%M UTC")

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="3D night railway of {escape(USERNAME)}'s repositories">
<defs>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#03070b"/><stop offset="0.55" stop-color="#0b1b2a"/><stop offset="1" stop-color="#05090f"/></linearGradient>
<radialGradient id="ember"><stop offset="0" stop-color="#ff5d3e" stop-opacity="0.28"/><stop offset="1" stop-color="#ff5d3e" stop-opacity="0"/></radialGradient>
{defs_cars}
</defs>
<rect width="{W}" height="{H}" rx="14" fill="url(#sky)" stroke="#263847"/>
{stars}
<circle cx="92" cy="120" r="17" fill="#f5f0dc"/><circle cx="100" cy="114" r="16" fill="#061019"/>
{ring(405, 'fill="#05090f" stroke="#1f3a4d"', -22)}
{ring(405, 'fill="#0a1520" stroke="#2b4a61" stroke-width="1.4"')}
{ring(300, 'fill="none" stroke="#173044" stroke-dasharray="2 6"')}
<ellipse cx="{CX}" cy="{CY}" rx="230" ry="115" fill="url(#ember)"><animate attributeName="opacity" values="0.55;1;0.55" dur="5s" repeatCount="indefinite"/></ellipse>
{ring(R, 'fill="none" stroke="#111d29" stroke-width="30"')}
<path d="{sleepers}" stroke="#3a4a5c" stroke-width="2.6"/>
{ring(R - 12, 'fill="none" stroke="#9fb2c4" stroke-width="1.6"')}
{ring(R + 12, 'fill="none" stroke="#9fb2c4" stroke-width="1.6"')}
<ellipse cx="{CX}" cy="{CY}" rx="{R}" ry="{R * K}" fill="none" stroke="#ff5d3e" stroke-width="2.2" stroke-linecap="round" pathLength="1000" stroke-dasharray="45 455"><animate attributeName="stroke-dashoffset" values="1000;0" dur="6s" repeatCount="indefinite"/></ellipse>
{trees}
{city}
{train}
{labels}
<text x="30" y="38" font-family="{MONO}" font-size="17" font-weight="700" fill="#f5f8fc">DEEP EXPRESS <tspan fill="#ff5d3e">//</tspan> COMMIT CITY</text>
<text x="30" y="56" font-family="{MONO}" font-size="10" fill="#7d92a6">@{escape(USERNAME)} · synced {now}</text>
{stats}
{legend}
<text x="{W - 30}" y="617.5" text-anchor="end" font-family="{MONO}" font-size="10" fill="#7d92a6">Car = repo · Tower height = commits · Color = language</text>
</svg>
"""
    os.makedirs(os.path.dirname(OUTPUT_SVG), exist_ok=True)
    with open(OUTPUT_SVG, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"[ok] Generated {OUTPUT_SVG} with {len(cars)} carriages.")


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