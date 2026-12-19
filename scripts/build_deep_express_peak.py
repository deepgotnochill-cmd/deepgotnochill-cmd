#!/usr/bin/env python3
"""Deep Express v2 Peak Edition - GitHub Profile SVG Generator (zero external deps)."""
import datetime
import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

USERNAME = os.environ.get("GITHUB_REPOSITORY_OWNER") or os.environ.get("GITHUB_ACTOR") or "deepgotnochill-cmd"
TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()
ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)

FONT_SANS = "Inter, 'SF Pro Display', 'Segoe UI', system-ui, -apple-system, sans-serif"
FONT_MONO = "'JetBrains Mono', 'SF Mono', 'Cascadia Code', Consolas, ui-monospace, monospace"

PALETTES = {
    "dark": {
        "bg0": "#031115", "bg1": "#061c22", "bg2": "#0b2f38", "glow": "#134d59",
        "grid": "#14434e", "grid_op": "0.34",
        "mtn_far": "#061f26", "mtn_mid": "#092a33", "mtn_near": "#062027",
        "mtn_edge": "#2a808f", "mtn_edge_far": "#174d58",
        "card_bg": "#071f26", "card_bg2": "#0a2a33", "card_border": "#1d525e", "pill_bg": "#09262e",
        "accent": "#2dd4bf", "accent_hi": "#76f2e2", "accent_dim": "#145e66",
        "orange": "#e86f51", "orange_hi": "#f4977d",
        "text": "#f0faf9", "muted": "#8eb8bc", "dim": "#56838b",
        "rail": "#357e8c", "rail_hi": "#6ad3cf", "sleeper": "#133840", "ballast": "#071d23",
        "catenary": "#25606c", "mast": "#1a4a55",
        "train_body": "#e8f3f2", "train_shade": "#bdd6d5", "train_roof": "#10343e",
        "train_glass": "#0a2830", "coach_label": "#edf8f7", "train_skirt": "#0d2b34",
        "wheel_rim": "#e6f2f1", "wheel_hub": "#2dd4bf", "wheel_in": "#0c2b33",
        "footer_bg": "#04151a", "beam": "#7ef7e8", "spark": "#a7fff3",
        "cell_0": "#0b272e", "cell_1": "#114650", "cell_2": "#197580", "cell_3": "#2dd4bf", "cell_4": "#76f2e2",
        "lang_ramp": ["#2dd4bf", "#76f2e2", "#e86f51", "#248694", "#55b0b8", "#175e69"],
        "star_op": "0.65",
    },
    "light": {
        "bg0": "#eaf4f4", "bg1": "#f5fbfb", "bg2": "#dceeee", "glow": "#b7dfdf",
        "grid": "#b3d1d3", "grid_op": "0.45",
        "mtn_far": "#d5e9e9", "mtn_mid": "#c4e0e1", "mtn_near": "#b5d6d8",
        "mtn_edge": "#1c7983", "mtn_edge_far": "#68a8ae",
        "card_bg": "#f7fcfc", "card_bg2": "#ebf5f5", "card_border": "#9cc4c7", "pill_bg": "#e4f1f1",
        "accent": "#0f766e", "accent_hi": "#0b5b55", "accent_dim": "#93c5c2",
        "orange": "#d45c3e", "orange_hi": "#e0785d",
        "text": "#072229", "muted": "#356169", "dim": "#5c868d",
        "rail": "#1b5e68", "rail_hi": "#0f766e", "sleeper": "#97b9bc", "ballast": "#cbe3e4",
        "catenary": "#63989e", "mast": "#4d858c",
        "train_body": "#0e333c", "train_shade": "#082229", "train_roof": "#1f5a67",
        "train_glass": "#d2eceb", "coach_label": "#072229", "train_skirt": "#06191f",
        "wheel_rim": "#dfefef", "wheel_hub": "#0f766e", "wheel_in": "#e8f5f5",
        "footer_bg": "#dfefef", "beam": "#0f766e", "spark": "#d45c3e",
        "cell_0": "#daeaea", "cell_1": "#a8d3d2", "cell_2": "#54afa9", "cell_3": "#14827c", "cell_4": "#083a42",
        "lang_ramp": ["#0f766e", "#1d9a9c", "#d45c3e", "#388e99", "#0a4b52", "#69a9ae"],
        "star_op": "0.0",
    },
}


def esc(text):
    return escape(str(text), {'"': "&quot;", "'": "&apos;"})


def api_json(url, method="GET", body=None):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "deep-express-peak-builder",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    data = json.dumps(body).encode("utf-8") if body is not None else None
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_github_stats():
    stats = {
        "repos": "—",
        "stars": "—",
        "followers": "—",
        "contributions": "VIA CI",
        "streak": "SYNCING",
        "longest_streak": 0,
        "has_graphql": False,
        "langs": [("Python", 38), ("TypeScript", 28), ("C++", 14), ("JavaScript", 12), ("HTML", 8)],
        "spark": [],
        "updated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    }
    try:
        user = api_json(f"https://api.github.com/users/{USERNAME}")
        stats["repos"] = str(user.get("public_repos", 0))
        stats["followers"] = str(user.get("followers", 0))
    except Exception:
        pass

    try:
        repos = api_json(f"https://api.github.com/users/{USERNAME}/repos?per_page=100&sort=updated")
        stars = 0
        lang_counts = {}
        for r in repos:
            if r.get("fork"):
                continue
            stars += int(r.get("stargazers_count", 0) or 0)
            lang = r.get("language")
            if lang:
                lang_counts[lang] = lang_counts.get(lang, 0) + 1
        stats["stars"] = str(stars)
        if lang_counts:
            stats["langs"] = sorted(lang_counts.items(), key=lambda x: -x[1])[:6]
    except Exception:
        pass

    if TOKEN:
        query = """
        query($login: String!) {
          user(login: $login) {
            contributionsCollection {
              contributionCalendar {
                totalContributions
                weeks {
                  contributionDays {
                    contributionCount
                    date
                  }
                }
              }
            }
          }
        }
        """
        try:
            gql = api_json(
                "https://api.github.com/graphql",
                method="POST",
                body={"query": query, "variables": {"login": USERNAME}},
            )
            cal = gql["data"]["user"]["contributionsCollection"]["contributionCalendar"]
            days = [d for w in cal["weeks"] for d in w["contributionDays"]]
            days.sort(key=lambda d: d["date"])
            stats["contributions"] = f'{cal["totalContributions"]:,}'
            longest = 0
            run = 0
            for d in days:
                if d["contributionCount"] > 0:
                    run += 1
                    longest = max(longest, run)
                else:
                    run = 0
            cur = 0
            for d in reversed(days):
                if d["contributionCount"] > 0:
                    cur += 1
                elif cur == 0:
                    continue
                else:
                    break
            stats["streak"] = f"{cur}d"
            stats["longest_streak"] = longest
            stats["spark"] = [d["contributionCount"] for d in days[-28:]]
            stats["has_graphql"] = True
        except Exception:
            pass
    return stats


def build_hero(mode):
    c = PALETTES[mode]
    m = mode

    # Telemetry grid
    grid = []
    for x in range(48, 1200, 48):
        grid.append(f'<line x1="{x}" y1="0" x2="{x}" y2="293" stroke="{c["grid"]}" stroke-width="0.6" opacity="{c["grid_op"]}"/>')
    for y in range(36, 293, 36):
        grid.append(f'<line x1="0" y1="{y}" x2="1200" y2="{y}" stroke="{c["grid"]}" stroke-width="0.6" opacity="{c["grid_op"]}"/>')

    # Subtle twinkling sky dots (dark mode only)
    stars = []
    if float(c["star_op"]) > 0:
        pts = [(220, 32, 1.1, "4.2s"), (435, 24, 0.9, "3.1s"), (540, 44, 1.2, "5.0s"), (660, 26, 1.0, "3.8s"),
               (755, 58, 1.3, "4.5s"), (825, 22, 1.0, "3.4s"), (1145, 138, 1.1, "4.1s"), (1168, 28, 0.9, "5.3s")]
        for sx, sy, sr, sdur in pts:
            stars.append(
                f'<circle cx="{sx}" cy="{sy}" r="{sr}" fill="{c["accent_hi"]}" opacity="0.25">'
                f'<animate attributeName="opacity" values="0.15;0.85;0.15" dur="{sdur}" repeatCount="indefinite"/></circle>'
            )

    # Overhead catenary masts & sagging messenger wire (contact wire exact y=200)
    catenary = [f'<line x1="0" y1="200" x2="1200" y2="200" stroke="{c["catenary"]}" stroke-width="0.95" opacity="0.65"/>']
    masts_x = [110, 360, 610, 860, 1110]
    for i, mx in enumerate(masts_x):
        if mx < 1100:
            catenary.append(f'<rect x="{mx - 1.5}" y="176" width="3" height="117" fill="{c["mast"]}" opacity="0.58"/>')
            catenary.append(f'<line x1="{mx}" y1="181" x2="{mx}" y2="200" stroke="{c["catenary"]}" stroke-width="1" opacity="0.55"/>')
            catenary.append(f'<line x1="{mx - 10}" y1="181" x2="{mx + 12}" y2="181" stroke="{c["catenary"]}" stroke-width="1.2" opacity="0.58"/>')
        if i < len(masts_x) - 1:
            nx = masts_x[i + 1]
            mid = (mx + nx) / 2
            catenary.append(
                f'<path d="M {mx} 181 Q {mid:.0f} 197 {nx} 181" fill="none" stroke="{c["catenary"]}" stroke-width="0.75" opacity="0.45"/>'
            )

    # Sleepers (exact below railhead y=297)
    sleepers = [
        f'<rect x="{sx}" y="297" width="9" height="8" rx="1" fill="{c["sleeper"]}"/>'
        for sx in range(4, 1200, 20)
    ]

    # Wheel helper (cy=286, r=7 -> exact bottom y=293 on railhead)
    def wheel(wx):
        return (
            f'<g>'
            f'<circle cx="{wx}" cy="286" r="7" fill="{c["wheel_in"]}" stroke="{c["wheel_rim"]}" stroke-width="1.6"/>'
            f'<g>'
            f'<line x1="{wx - 4.2}" y1="286" x2="{wx + 4.2}" y2="286" stroke="{c["wheel_hub"]}" stroke-width="1.2"/>'
            f'<line x1="{wx}" y1="281.8" x2="{wx}" y2="290.2" stroke="{c["wheel_hub"]}" stroke-width="1.2"/>'
            f'<animateTransform attributeName="transform" type="rotate" from="0 {wx} 286" to="360 {wx} 286" dur="0.52s" repeatCount="indefinite"/>'
            f'</g>'
            f'<circle cx="{wx}" cy="286" r="2" fill="{c["wheel_rim"]}"/>'
            f'</g>'
        )

    # Build 5 articulated coaches (x=0..638) + locomotive (x=650..810) => total 810px
    coaches_labels = ["DEEP ARCHIVE", "HAND FRAME", "AQUANOVA", "BAHI ATLAS", "REVLYTH"]
    train = []

    # Under-train subtle glowing rail reflection
    train.append(f'<rect x="6" y="291" width="796" height="5" rx="2.5" fill="{c["accent"]}" opacity="0.22" filter="url(#soft-{m})"/>')

    for i, label in enumerate(coaches_labels):
        cx = i * 130
        # Coupler bellows on right
        train.append(f'<rect x="{cx + 118}" y="238" width="12" height="36" rx="1" fill="{c["train_skirt"]}"/>')
        train.append(f'<line x1="{cx + 122}" y1="238" x2="{cx + 122}" y2="274" stroke="{c["card_border"]}" stroke-width="0.9"/>')
        train.append(f'<line x1="{cx + 126}" y1="238" x2="{cx + 126}" y2="274" stroke="{c["card_border"]}" stroke-width="0.9"/>')
        # Coach shell
        train.append(f'<rect x="{cx}" y="230" width="118" height="48" rx="6" fill="url(#coach-{m})"/>')
        train.append(f'<rect x="{cx + 3}" y="230" width="112" height="5" rx="2.5" fill="{c["train_roof"]}"/>')
        # Panoramic dark window band
        train.append(f'<rect x="{cx + 7}" y="239" width="104" height="20" rx="3.5" fill="{c["train_glass"]}"/>')
        train.append(f'<rect x="{cx + 7}" y="239" width="104" height="20" rx="3.5" fill="none" stroke="{c["accent"]}" stroke-width="0.65" opacity="0.45"/>')
        # Specular glass highlight
        train.append(f'<line x1="{cx + 12}" y1="241" x2="{cx + 42}" y2="241" stroke="{c["accent_hi"]}" stroke-width="0.8" opacity="0.28"/>')
        # Label inside window band
        train.append(
            f'<text x="{cx + 59}" y="252.5" text-anchor="middle" font-family="{FONT_MONO}" '
            f'font-size="8.6" font-weight="700" letter-spacing="0.9" fill="{c["coach_label"]}">{esc(label)}</text>'
        )
        # Dual signature stripes (cyan + terracotta)
        train.append(f'<rect x="{cx + 2}" y="264" width="114" height="2.4" rx="1" fill="{c["accent"]}"/>')
        train.append(f'<rect x="{cx + 2}" y="270.5" width="114" height="3.8" rx="1" fill="{c["orange"]}"/>')
        # Undercarriage skirt & wheels
        train.append(f'<rect x="{cx + 8}" y="278" width="102" height="6" rx="2" fill="{c["train_skirt"]}"/>')
        train.append(wheel(cx + 22))
        train.append(wheel(cx + 96))

    # Terracotta rear marker tail-light on DEEP ARCHIVE coach
    train.append(f'<circle cx="1.5" cy="265" r="3" fill="{c["orange"]}" filter="url(#glow-{m})"/>')
    train.append(f'<circle cx="1.5" cy="265" r="1.4" fill="{c["orange_hi"]}"/>')

    # Locomotive (x=650..810)
    # Volumetric headlight beam cone ahead of nose
    train.append(f'<polygon points="808,266 1165,204 1165,308" fill="url(#beam-{m})" opacity="0.88"/>')
    train.append(f'<polygon points="808,266 1055,244 1055,292" fill="url(#beam-{m})" opacity="0.55"/>')

    # Pantograph touching catenary contact wire EXACTLY at y=200
    train.append(
        f'<g stroke="{c["accent_hi"]}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" fill="none">'
        f'<line x1="696" y1="230" x2="681" y2="215"/>'
        f'<line x1="681" y1="215" x2="701" y2="200"/>'
        f'<line x1="685" y1="200" x2="717" y2="200" stroke-width="2.4"/>'
        f'</g>'
    )
    train.append(
        f'<circle cx="701" cy="200" r="3.4" fill="{c["spark"]}" filter="url(#glow-{m})">'
        f'<animate attributeName="opacity" values="0.15;1;0.05;0.85;0.1;0.15" keyTimes="0;0.06;0.14;0.52;0.58;1" dur="3.6s" repeatCount="indefinite"/>'
        f'</circle>'
    )

    # Locomotive aerodynamic bullet shell
    loco_path = "M 650 230 L 744 230 C 776 230, 803 251, 809 271 Q 811 278, 801 278 L 650 278 Z"
    train.append(f'<path d="{loco_path}" fill="url(#coach-{m})"/>')
    train.append(f'<rect x="652" y="230" width="90" height="5" rx="2.5" fill="{c["train_roof"]}"/>')
    # Driver windshield tinted dark glass
    train.append(f'<path d="M 740 236 L 758 236 C 772 236, 787 247, 791 257 L 740 257 Z" fill="{c["train_glass"]}"/>')
    train.append(f'<path d="M 740 236 L 758 236 C 772 236, 787 247, 791 257 L 740 257 Z" fill="none" stroke="{c["accent"]}" stroke-width="0.7" opacity="0.6"/>')
    train.append(f'<line x1="747" y1="239" x2="774" y2="239" stroke="{c["accent_hi"]}" stroke-width="1" opacity="0.35"/>')
    # Locomotive badge (IITG · DDUC)
    train.append(f'<rect x="657" y="239" width="76" height="20" rx="3.5" fill="{c["train_glass"]}"/>')
    train.append(
        f'<text x="695" y="252.5" text-anchor="middle" font-family="{FONT_MONO}" '
        f'font-size="8.4" font-weight="700" letter-spacing="0.7" fill="{c["coach_label"]}">IITG · DDUC</text>'
    )
    # Stripes along locomotive
    train.append(f'<path d="M 652 264 L 796 264 L 799 266.4 L 652 266.4 Z" fill="{c["accent"]}"/>')
    train.append(f'<path d="M 652 270.5 L 806 270.5 L 807.5 274.3 L 652 274.3 Z" fill="{c["orange"]}"/>')
    # Twin LED headlight
    train.append(f'<circle cx="804.5" cy="267" r="3.4" fill="{c["spark"]}" filter="url(#glow-{m})"/>')
    train.append(f'<circle cx="804.5" cy="267" r="1.7" fill="#ffffff"/>')
    # Undercarriage & 3 locomotive wheels
    train.append(f'<rect x="656" y="278" width="141" height="6" rx="2" fill="{c["train_skirt"]}"/>')
    train.append(wheel(674))
    train.append(wheel(712))
    train.append(wheel(778))

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 360" width="1200" height="360" role="img" aria-label="Deep Express - Deep Datta Chaudhury">
  <defs>
    <clipPath id="frame-{m}"><rect x="0" y="0" width="1200" height="360" rx="16"/></clipPath>
    <linearGradient id="bg-{m}" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{c['bg0']}"/>
      <stop offset="56%" stop-color="{c['bg1']}"/>
      <stop offset="100%" stop-color="{c['bg2']}"/>
    </linearGradient>
    <radialGradient id="haze-{m}" cx="65%" cy="72%" r="48%">
      <stop offset="0%" stop-color="{c['glow']}" stop-opacity="0.72"/>
      <stop offset="100%" stop-color="{c['bg1']}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="coach-{m}" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{c['train_body']}"/>
      <stop offset="100%" stop-color="{c['train_shade']}"/>
    </linearGradient>
    <linearGradient id="beam-{m}" x1="0%" y1="50%" x2="100%" y2="50%">
      <stop offset="0%" stop-color="{c['beam']}" stop-opacity="0.46"/>
      <stop offset="40%" stop-color="{c['beam']}" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="{c['beam']}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="sweep-{m}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{c['accent']}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{c['accent']}" stop-opacity="0.065"/>
      <stop offset="100%" stop-color="{c['accent']}" stop-opacity="0"/>
    </linearGradient>
    <filter id="glow-{m}" x="-60%" y="-60%" width="220%" height="220%">
      <feGaussianBlur stdDeviation="3.2" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <filter id="soft-{m}" x="-20%" y="-120%" width="140%" height="340%">
      <feGaussianBlur stdDeviation="3.6"/>
    </filter>
  </defs>

  <g clip-path="url(#frame-{m})">
    <!-- Background & atmosphere -->
    <rect x="0" y="0" width="1200" height="360" fill="url(#bg-{m})"/>
    <rect x="0" y="0" width="1200" height="300" fill="url(#haze-{m})"/>
    {''.join(grid)}
    {''.join(stars)}

    <!-- Subtle radar light sweep -->
    <rect x="-320" y="0" width="320" height="293" fill="url(#sweep-{m})">
      <animateTransform attributeName="transform" type="translate" from="0 0" to="1600 0" dur="14s" repeatCount="indefinite"/>
    </rect>

    <!-- Layered geometric wireframe mountains -->
    <polygon points="0,293 0,248 160,168 315,244 490,152 675,242 845,148 1020,236 1165,168 1200,192 1200,293"
             fill="{c['mtn_far']}" stroke="{c['mtn_edge_far']}" stroke-width="0.9"/>
    <polygon points="0,293 90,224 235,176 410,256 620,162 795,250 960,178 1130,248 1200,218 1200,293"
             fill="{c['mtn_mid']}" stroke="{c['mtn_edge']}" stroke-width="1.15" opacity="0.92"/>
    <line x1="620" y1="162" x2="620" y2="293" stroke="{c['mtn_edge_far']}" stroke-width="0.7" opacity="0.45"/>
    <line x1="235" y1="176" x2="235" y2="293" stroke="{c['mtn_edge_far']}" stroke-width="0.7" opacity="0.45"/>
    <line x1="960" y1="178" x2="960" y2="293" stroke="{c['mtn_edge_far']}" stroke-width="0.7" opacity="0.45"/>
    <polygon points="0,293 0,264 140,226 300,278 485,222 720,280 885,232 1080,274 1200,248 1200,293"
             fill="{c['mtn_near']}" stroke="{c['mtn_edge']}" stroke-width="0.95" opacity="0.88"/>

    <!-- Overhead catenary & masts (exact contact wire y=200) -->
    {''.join(catenary)}

    <!-- Dual-aspect trackside signal (head cleanly above roofline y=230) -->
    <g>
      <rect x="1108" y="218" width="4" height="75" fill="{c['mast']}"/>
      <rect x="1100" y="164" width="20" height="54" rx="7" fill="{c['card_bg']}" stroke="{c['card_border']}" stroke-width="1.2"/>
      <circle cx="1110" cy="180" r="5" fill="{c['accent']}" filter="url(#glow-{m})">
        <animate attributeName="opacity" values="1;1;0.22;0.22;1" keyTimes="0;0.48;0.55;0.74;0.82" dur="16s" repeatCount="indefinite"/>
      </circle>
      <circle cx="1110" cy="202" r="5" fill="{c['orange']}" filter="url(#glow-{m})">
        <animate attributeName="opacity" values="0.18;0.18;1;1;0.18" keyTimes="0;0.48;0.55;0.74;0.82" dur="16s" repeatCount="indefinite"/>
      </circle>
    </g>

    <!-- Track embankment, sleepers, steel railhead (y=293) & data pulse -->
    <rect x="0" y="293" width="1200" height="25" fill="{c['ballast']}"/>
    {''.join(sleepers)}
    <rect x="0" y="293" width="1200" height="4" fill="{c['rail']}"/>
    <line x1="0" y1="293.5" x2="1200" y2="293.5" stroke="{c['rail_hi']}" stroke-width="1" opacity="0.65"/>
    <line x1="0" y1="295" x2="1200" y2="295" stroke="{c['accent_hi']}" stroke-width="1.2"
          stroke-dasharray="36 220" opacity="0.6">
      <animate attributeName="stroke-dashoffset" from="256" to="0" dur="3.4s" repeatCount="indefinite"/>
    </line>

    <!-- Deep Express Train (starts dead-center x=195 at t=0!) -->
    <g transform="translate(195 0)">
      <animateTransform attributeName="transform" type="translate"
        values="195 0; 1280 0; -850 0; 195 0"
        keyTimes="0; 0.5094; 0.5095; 1"
        calcMode="linear" dur="16s" repeatCount="indefinite"/>
      {''.join(train)}
    </g>

    <!-- Hero typography (crisp, unobstructed) -->
    <circle cx="51" cy="40" r="3.4" fill="{c['orange']}"/>
    <text x="62" y="44" font-family="{FONT_MONO}" font-size="11" font-weight="600" letter-spacing="2.3" fill="{c['accent']}">ROUTE // NEW DELHI &#x2192; IIT GUWAHATI &#x00B7; EXPRESS LINE</text>
    <text x="45" y="98" font-family="{FONT_SANS}" font-size="47" font-weight="800" letter-spacing="1.2" fill="{c['text']}">DEEP DATTA CHAUDHURY</text>
    <text x="46" y="128" font-family="{FONT_MONO}" font-size="12.2" font-weight="500" letter-spacing="1.5" fill="{c['muted']}">CREATOR OF BAHI ATLAS &#x00B7; BUILDER OF REVLYTH &#x00B7; THE DEEP ARCHIVE</text>

    <!-- Right-side Express Telemetry glass pill -->
    <g>
      <rect x="886" y="42" width="268" height="68" rx="10" fill="{c['pill_bg']}" fill-opacity="0.88" stroke="{c['card_border']}" stroke-width="1.1"/>
      <circle cx="910" cy="66" r="4" fill="{c['orange']}"/>
      <circle cx="910" cy="66" r="4" fill="none" stroke="{c['orange']}" stroke-width="1.2">
        <animate attributeName="r" values="4;10;4" dur="2.4s" repeatCount="indefinite"/>
        <animate attributeName="opacity" values="0.85;0;0.85" dur="2.4s" repeatCount="indefinite"/>
      </circle>
      <text x="924" y="70" font-family="{FONT_MONO}" font-size="11" font-weight="700" letter-spacing="1.8" fill="{c['text']}">EXPRESS TELEMETRY</text>
      <text x="905" y="93" font-family="{FONT_MONO}" font-size="10.2" font-weight="500" letter-spacing="1.4" fill="{c['accent']}">AI &#x00B7; FULL-STACK &#x00B7; EMBEDDED</text>
    </g>

    <!-- Footer telemetry bar -->
    <rect x="0" y="318" width="1200" height="42" fill="{c['footer_bg']}"/>
    <line x1="0" y1="318" x2="1200" y2="318" stroke="{c['card_border']}" stroke-width="1"/>
    <text x="46" y="343" font-family="{FONT_MONO}" font-size="11" font-weight="600" letter-spacing="1.8" fill="{c['accent']}">CODE. LEARN. IMPROVE. REPEAT.</text>
    <rect x="285" y="333.5" width="6.5" height="11" fill="{c['accent']}">
      <animate attributeName="opacity" values="1;1;0;0" keyTimes="0;0.49;0.5;1" dur="1.1s" repeatCount="indefinite"/>
    </rect>
    <text x="600" y="343" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.5" letter-spacing="1.4" fill="{c['dim']}">28.61&#x00B0;N 77.21&#x00B0;E  &#x2500;&#x2500;&#x2500;&#x2500;&#x2500;&#x2500;  26.19&#x00B0;N 91.74&#x00B0;E</text>
    <text x="1154" y="343" text-anchor="end" font-family="{FONT_MONO}" font-size="11" font-weight="600" letter-spacing="0.8" fill="{c['accent']}">deepdattachaudhury.vercel.app</text>
  </g>

  <rect x="0.75" y="0.75" width="1198.5" height="358.5" rx="15.25" fill="none" stroke="{c['card_border']}" stroke-width="1.2"/>
</svg>'''


def build_divider(mode):
    c = PALETTES[mode]
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 18" width="1200" height="18">
  <line x1="0" y1="9" x2="1200" y2="9" stroke="{c['card_border']}" stroke-width="1"/>
  <line x1="0" y1="9" x2="1200" y2="9" stroke="{c['accent']}" stroke-width="1.6" stroke-dasharray="90 1110">
    <animate attributeName="stroke-dashoffset" from="1200" to="0" dur="4.6s" repeatCount="indefinite"/>
  </line>
  <circle cx="600" cy="9" r="2.6" fill="{c['orange']}"/>
</svg>'''


def build_section(mode, idx, title, sub):
    c = PALETTES[mode]
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 48" width="1200" height="48">
  <circle cx="8" cy="24" r="3.4" fill="{c['orange']}"/>
  <text x="20" y="29" font-family="{FONT_MONO}" font-size="13.5" font-weight="700" letter-spacing="2.4" fill="{c['accent']}">{esc(idx)} //</text>
  <text x="72" y="29" font-family="{FONT_SANS}" font-size="17" font-weight="800" letter-spacing="1.8" fill="{c['text']}">{esc(title)}</text>
  <text x="1196" y="28" text-anchor="end" font-family="{FONT_MONO}" font-size="10.2" letter-spacing="1.6" fill="{c['dim']}">{esc(sub)}</text>
  <line x1="0" y1="44" x2="1200" y2="44" stroke="{c['card_border']}" stroke-width="1"/>
  <rect x="0" y="43" width="140" height="2" fill="{c['accent']}"/>
</svg>'''


def build_project_card(mode, stop_tag, badge, title, line1, line2, tags, motif_key):
    c = PALETTES[mode]
    m = f"{mode}-{motif_key}"
    motifs = {
        "revlyth": (
            f'<g stroke="{c["accent"]}" stroke-width="1.2" opacity="0.28" fill="none">'
            f'<line x1="458" y1="54" x2="516" y2="86"/><line x1="516" y1="86" x2="480" y2="126"/>'
            f'<line x1="516" y1="86" x2="554" y2="62"/><line x1="480" y1="126" x2="544" y2="126"/>'
            f'<circle cx="458" cy="54" r="5" fill="{c["accent"]}"/><circle cx="516" cy="86" r="6" fill="{c["orange"]}"/>'
            f'<circle cx="480" cy="126" r="4.5" fill="{c["accent"]}"/><circle cx="554" cy="62" r="4.5" fill="{c["accent"]}"/>'
            f'<circle cx="544" cy="126" r="4" fill="{c["accent"]}"/></g>'
        ),
        "bahiatlas": (
            f'<g opacity="0.26">'
            f'<rect x="464" y="102" width="14" height="32" rx="2" fill="{c["accent"]}"/>'
            f'<rect x="486" y="84" width="14" height="50" rx="2" fill="{c["accent"]}"/>'
            f'<rect x="508" y="64" width="14" height="70" rx="2" fill="{c["orange"]}"/>'
            f'<rect x="530" y="76" width="14" height="58" rx="2" fill="{c["accent"]}"/>'
            f'<path d="M 464 94 L 493 74 L 515 52 L 544 66" fill="none" stroke="{c["accent_hi"]}" stroke-width="1.6"/>'
            f'</g>'
        ),
        "aquanova": (
            f'<g fill="none" opacity="0.34">'
            f'<path d="M 448 96 Q 466 56, 484 96 T 520 96 T 556 96" stroke="{c["accent"]}" stroke-width="2"/>'
            f'<path d="M 448 110 Q 466 80, 484 110 T 520 110 T 556 110" stroke="{c["orange"]}" stroke-width="1.2"/>'
            f'<circle cx="502" cy="96" r="24" stroke="{c["card_border"]}" stroke-dasharray="4 4"/>'
            f'</g>'
        ),
        "handframe": (
            f'<g stroke="{c["accent"]}" stroke-width="1.4" fill="none" opacity="0.32">'
            f'<path d="M 462 72 L 462 56 L 478 56"/><path d="M 542 56 L 558 56 L 558 72"/>'
            f'<path d="M 462 122 L 462 138 L 478 138"/><path d="M 542 138 L 558 138 L 558 122"/>'
            f'<rect x="486" y="74" width="48" height="46" rx="6" stroke="{c["orange"]}" stroke-dasharray="5 3"/>'
            f'<circle cx="510" cy="97" r="6" fill="{c["accent"]}"/>'
            f'</g>'
        ),
    }

    pill_svg = []
    px = 26
    for t in tags:
        tw = max(56, len(t) * 7.6 + 22)
        pill_svg.append(f'<rect x="{px}" y="148" width="{tw:.0f}" height="24" rx="5" fill="{c["pill_bg"]}" stroke="{c["card_border"]}" stroke-width="0.9"/>')
        pill_svg.append(f'<text x="{px + tw / 2:.1f}" y="164" text-anchor="middle" font-family="{FONT_MONO}" font-size="10.2" font-weight="600" fill="{c["muted"]}">{esc(t)}</text>')
        px += tw + 8

    dot_color = c["accent"] if "LIVE" in badge else c["orange"]
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 588 196" width="588" height="196">
  <defs>
    <linearGradient id="cg-{m}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{c['card_bg']}"/>
      <stop offset="100%" stop-color="{c['card_bg2']}"/>
    </linearGradient>
  </defs>
  <rect x="0.75" y="0.75" width="586.5" height="194.5" rx="13" fill="url(#cg-{m})" stroke="{c['card_border']}" stroke-width="1.2"/>
  <rect x="26" y="0.75" width="110" height="2.4" fill="{dot_color}"/>
  {motifs.get(motif_key, "")}
  <circle cx="32" cy="30" r="3.2" fill="{dot_color}"/>
  <text x="42" y="34" font-family="{FONT_MONO}" font-size="10.2" font-weight="600" letter-spacing="1.6" fill="{c['accent']}">{esc(stop_tag)} // {esc(badge)}</text>
  <text x="560" y="35" text-anchor="end" font-family="{FONT_MONO}" font-size="14" font-weight="700" fill="{c['muted']}">&#x2197;</text>
  <text x="26" y="76" font-family="{FONT_SANS}" font-size="27" font-weight="800" letter-spacing="0.2" fill="{c['text']}">{esc(title)}</text>
  <text x="26" y="106" font-family="{FONT_SANS}" font-size="13.5" fill="{c['muted']}">{esc(line1)}</text>
  <text x="26" y="126" font-family="{FONT_SANS}" font-size="13.5" fill="{c['muted']}">{esc(line2)}</text>
  {''.join(pill_svg)}
</svg>'''


def build_arsenal(mode):
    c = PALETTES[mode]
    rows = [
        ("LANGUAGES", ["Python", "TypeScript", "JavaScript", "C / C++", "SQL", "LaTeX"]),
        ("WEB & MOTION", ["Next.js", "React", "Tailwind CSS", "Framer Motion", "Vercel"]),
        ("AI & VISION", ["OpenCV", "PyTorch", "RAG / Vectors", "LLM Agents", "Data Science"]),
        ("EMBEDDED & SIM", ["ESP32", "Arduino", "CoppeliaSim", "Sensors / IoT", "e-Yantra"]),
        ("INFRA & DESIGN", ["Git / Actions", "PostgreSQL", "Render", "PowerShell", "SVG / Figma"]),
    ]
    body = []
    for r_idx, (cat, items) in enumerate(rows):
        ry = 34 + r_idx * 50
        if r_idx > 0:
            body.append(f'<line x1="28" y1="{ry - 18}" x2="1172" y2="{ry - 18}" stroke="{c["card_border"]}" stroke-width="0.7" opacity="0.55"/>')
        body.append(f'<circle cx="36" cy="{ry + 7}" r="2.8" fill="{c["orange"] if r_idx % 2 else c["accent"]}"/>')
        body.append(f'<text x="50" y="{ry + 11}" font-family="{FONT_MONO}" font-size="11.2" font-weight="700" letter-spacing="1.8" fill="{c["accent"]}">{esc(cat)}</text>')
        px = 248
        for item in items:
            pw = max(112, len(item) * 8.4 + 34)
            body.append(f'<rect x="{px}" y="{ry - 8}" width="{pw:.0f}" height="29" rx="6" fill="{c["pill_bg"]}" stroke="{c["card_border"]}" stroke-width="0.95"/>')
            body.append(f'<text x="{px + pw / 2:.1f}" y="{ry + 11}" text-anchor="middle" font-family="{FONT_MONO}" font-size="11.4" font-weight="600" fill="{c["text"]}">{esc(item)}</text>')
            px += pw + 12

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 284" width="1200" height="284">
  <rect x="0.75" y="0.75" width="1198.5" height="282.5" rx="14" fill="{c['card_bg']}" stroke="{c['card_border']}" stroke-width="1.2"/>
  {''.join(body)}
</svg>'''


def build_telemetry(mode, stats):
    c = PALETTES[mode]
    kpis = [
        ("1Y CONTRIBUTIONS", stats["contributions"], f'Longest {stats["longest_streak"]}d' if stats["has_graphql"] else "GitHub Actions GraphQL", c["accent"]),
        ("PUBLIC REPOS", stats["repos"], "Original & active", c["orange"]),
        ("TOTAL STARS", stats["stars"], "Community signals", c["accent"]),
        ("FOLLOWERS", stats["followers"], f'Streak {stats["streak"]}', c["accent_hi"]),
    ]

    cells = []
    for i, (lbl, val, sub, col) in enumerate(kpis):
        kx = 26 + i * 290
        cells.append(f'<rect x="{kx}" y="24" width="278" height="92" rx="10" fill="{c["pill_bg"]}" stroke="{c["card_border"]}" stroke-width="1"/>')
        cells.append(f'<rect x="{kx + 18}" y="24" width="44" height="2.2" fill="{col}"/>')
        cells.append(f'<text x="{kx + 18}" y="48" font-family="{FONT_MONO}" font-size="9.8" font-weight="700" letter-spacing="1.5" fill="{c["dim"]}">{esc(lbl)}</text>')
        cells.append(f'<text x="{kx + 18}" y="82" font-family="{FONT_SANS}" font-size="28" font-weight="800" fill="{c["text"]}">{esc(val)}</text>')
        cells.append(f'<text x="{kx + 18}" y="102" font-family="{FONT_MONO}" font-size="10" fill="{c["muted"]}">{esc(sub)}</text>')

    # Language spectrum stacked bar
    langs = stats["langs"]
    total = sum(v for _, v in langs) or 1
    bar_x = 26
    bar_w = 700
    bar_parts = []
    legend_parts = []
    cur_x = bar_x
    lx = 26
    for i, (lname, count) in enumerate(langs):
        col = c["lang_ramp"][i % len(c["lang_ramp"])]
        pct = count / total
        seg_w = max(8, pct * bar_w)
        if i == len(langs) - 1:
            seg_w = max(6, (bar_x + bar_w) - cur_x)
        bar_parts.append(f'<rect x="{cur_x:.1f}" y="162" width="{seg_w:.1f}" height="12" fill="{col}"/>')
        cur_x += seg_w
        legend_parts.append(f'<circle cx="{lx + 4}" cy="196" r="3.6" fill="{col}"/>')
        legend_parts.append(
            f'<text x="{lx + 14}" y="200" font-family="{FONT_MONO}" font-size="10.4" fill="{c["muted"]}">'
            f'{esc(lname)} {pct * 100:.0f}%</text>'
        )
        lx += max(96, len(lname) * 7.2 + 52)

    # 28-day sparkline on the right
    spark_svg = []
    spark = stats["spark"]
    sx0 = 768
    sw = 406
    if spark:
        mx = max(spark) or 1
        step = sw / len(spark)
        for i, cnt in enumerate(spark):
            bh = max(4, (cnt / mx) * 52)
            col = c["orange"] if cnt == mx and cnt > 0 else (c["cell_0"] if cnt == 0 else (c["cell_2"] if cnt < mx * 0.5 else c["cell_3"]))
            spark_svg.append(
                f'<rect x="{sx0 + i * step:.1f}" y="{204 - bh:.1f}" width="{max(4, step - 3.6):.1f}" height="{bh:.1f}" rx="2" fill="{col}"/>'
            )
    else:
        for i in range(28):
            h = 8 + ((i * 11) % 24)
            spark_svg.append(
                f'<rect x="{sx0 + i * (sw / 28):.1f}" y="{204 - h:.1f}" width="10" height="{h:.1f}" rx="2" fill="{c["cell_1"]}" opacity="0.55"/>'
            )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 248" width="1200" height="248">
  <defs>
    <clipPath id="lbar-{mode}"><rect x="26" y="162" width="700" height="12" rx="6"/></clipPath>
  </defs>
  <rect x="0.75" y="0.75" width="1198.5" height="246.5" rx="14" fill="{c['card_bg']}" stroke="{c['card_border']}" stroke-width="1.2"/>
  {''.join(cells)}
  <text x="26" y="150" font-family="{FONT_MONO}" font-size="10.2" font-weight="700" letter-spacing="1.6" fill="{c['accent']}">TOP LANGUAGES // PUBLIC REPOS</text>
  <rect x="26" y="162" width="700" height="12" rx="6" fill="{c['cell_0']}"/>
  <g clip-path="url(#lbar-{mode})">{''.join(bar_parts)}</g>
  {''.join(legend_parts)}
  <text x="768" y="150" font-family="{FONT_MONO}" font-size="10.2" font-weight="700" letter-spacing="1.6" fill="{c['accent']}">28-DAY ACTIVITY PULSE</text>
  {''.join(spark_svg)}
  <line x1="26" y1="220" x2="1174" y2="220" stroke="{c['card_border']}" stroke-width="0.8" opacity="0.6"/>
  <circle cx="32" cy="233" r="2.8" fill="{c['accent']}"/>
  <text x="42" y="236.5" font-family="{FONT_MONO}" font-size="9.6" letter-spacing="1.2" fill="{c['dim']}">SELF-HOSTED SVG TELEMETRY &#x00B7; ZERO EXTERNAL WIDGETS &#x00B7; UPDATED {esc(stats["updated"])}</text>
  <text x="1174" y="236.5" text-anchor="end" font-family="{FONT_MONO}" font-size="9.6" letter-spacing="1.2" fill="{c['dim']}">@{esc(USERNAME)}</text>
</svg>'''


def build_footer(mode):
    c = PALETTES[mode]
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 128" width="1200" height="128">
  <rect x="0.75" y="0.75" width="1198.5" height="126.5" rx="14" fill="{c['footer_bg']}" stroke="{c['card_border']}" stroke-width="1.2"/>
  <circle cx="34" cy="34" r="3.4" fill="{c['orange']}">
    <animate attributeName="opacity" values="1;0.3;1" dur="2.1s" repeatCount="indefinite"/>
  </circle>
  <text x="46" y="38" font-family="{FONT_MONO}" font-size="10.6" font-weight="700" letter-spacing="1.8" fill="{c['accent']}">CURRENTLY BUILDING</text>
  <text x="242" y="38" font-family="{FONT_SANS}" font-size="13.5" font-weight="600" fill="{c['text']}">Guidlo (Product Innovation &#x00B7; Kolkata)  &#x00B7;  Revlyth  &#x00B7;  eYRC 2026&#x2013;27</text>

  <!-- Animated DEL -> GAU line -->
  <text x="34" y="76" font-family="{FONT_MONO}" font-size="11.5" font-weight="700" letter-spacing="1.5" fill="{c['text']}">DEL</text>
  <line x1="78" y1="72" x2="1122" y2="72" stroke="{c['card_border']}" stroke-width="2"/>
  <line x1="78" y1="72" x2="1122" y2="72" stroke="{c['accent']}" stroke-width="2" stroke-dasharray="120 960">
    <animate attributeName="stroke-dashoffset" from="1080" to="0" dur="5.2s" repeatCount="indefinite"/>
  </line>
  <circle cx="78" cy="72" r="4.5" fill="{c['accent']}"/>
  <circle cx="600" cy="72" r="4.5" fill="{c['orange']}"/>
  <circle cx="1122" cy="72" r="4.5" fill="{c['accent']}"/>
  <text x="1166" y="76" text-anchor="end" font-family="{FONT_MONO}" font-size="11.5" font-weight="700" letter-spacing="1.5" fill="{c['text']}">GAU</text>

  <text x="600" y="106" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.8" letter-spacing="1.6" fill="{c['dim']}">DEEP DATTA CHAUDHURY  &#x00B7;  B.SC. (HONS.) ELECTRONICS (DU) &#x00D7; DS &amp; AI (IITG)  &#x00B7;  NEXT STOP: M.TECH DEEP TECH</text>
</svg>'''


def write_pair(stem, fn):
    for mode in ("dark", "light"):
        out = ASSETS / f"{stem}-{mode}.svg"
        out.write_text(fn(mode), encoding="utf-8")


def main():
    stats = fetch_github_stats()
    write_pair("hero-peak", build_hero)
    write_pair("divider", build_divider)
    write_pair("sec-stops", lambda m: build_section(m, "01", "ENGINEERING STOPS", "FLAGSHIP BUILDS & ACTIVE DEPLOYMENTS"))
    write_pair("sec-arsenal", lambda m: build_section(m, "02", "TECHNICAL ARSENAL", "STACK, SYSTEMS & RESEARCH TOOLING"))
    write_pair("sec-telemetry", lambda m: build_section(m, "03", "LIVE TELEMETRY", "GITHUB PULSE & LANGUAGE SPECTRUM"))
    write_pair("sec-connect", lambda m: build_section(m, "04", "SIGNAL & TERMINUS", "COLLABORATION & ROUTE STATUS"))
    write_pair("card-revlyth", lambda m: build_project_card(
        m, "STOP 01", "LIVE", "Revlyth",
        "AI GitHub repository intelligence with commit",
        "explorer, file maps & revision-pinned citations.",
        ["Next.js", "PostgreSQL", "RAG"], "revlyth"
    ))
    write_pair("card-bahiatlas", lambda m: build_project_card(
        m, "STOP 02", "REPO", "Bahi Atlas",
        "Structured ledger & financial tracking workflows",
        "engineered for clarity, speed, and zero clutter.",
        ["TypeScript", "Analytics", "Web App"], "bahiatlas"
    ))
    write_pair("card-aquanova", lambda m: build_project_card(
        m, "STOP 03", "LIVE", "AquaNova",
        "ESP32 embedded water-leak detection system built",
        "for real-time monitoring and rapid hardware alerts.",
        ["ESP32", "IoT", "Sensors"], "aquanova"
    ))
    write_pair("card-handframe", lambda m: build_project_card(
        m, "STOP 04", "LIVE", "Hand Frame AR",
        "Real-time browser AR & hand-tracking studio driven",
        "by low-latency computer vision inside the web.",
        ["OpenCV", "AR", "Vision"], "handframe"
    ))
    write_pair("arsenal", build_arsenal)
    write_pair("telemetry", lambda m: build_telemetry(m, stats))
    write_pair("footer-peak", build_footer)
    print(f"Generated 26 Deep Express Peak SVGs in {ASSETS}")


if __name__ == "__main__":
    main()