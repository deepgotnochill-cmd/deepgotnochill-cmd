#!/usr/bin/env python3
"""Generate dark/light editorial SVG assets for deepgotnochill-cmd profile README."""

import argparse
import datetime
import html
import json
import os
import pathlib
import sys
import urllib.error
import urllib.request

PALETTES = {
    "dark": {
        "bg": "#060809",
        "bg_alt": "#0b1012",
        "glow": "#0d2a2f",
        "border": "#1b2427",
        "grid": "#182225",
        "contour": "#1e3237",
        "ink": "#f2f7f8",
        "muted": "#8ea2a8",
        "dim": "#596d73",
        "accent": "#afdde5",
        "accent_soft": "#0f424a",
        "terra": "#c96a4b",
        "rail": "#3b5258",
        "win": "#173c44",
        "win_active": "#afdde5",
        "track_bar": "#141d20",
        "langs": ["#afdde5", "#3d8b96", "#c96a4b", "#5c6f75"],
    },
    "light": {
        "bg": "#f7f9f9",
        "bg_alt": "#eef3f4",
        "glow": "#dfeef1",
        "border": "#d6e0e2",
        "grid": "#e2eaec",
        "contour": "#c4d7dc",
        "ink": "#0c1416",
        "muted": "#4c6167",
        "dim": "#75898f",
        "accent": "#024950",
        "accent_soft": "#cfe5e9",
        "terra": "#964734",
        "rail": "#8ba2a8",
        "win": "#bdd8dd",
        "win_active": "#024950",
        "track_bar": "#e3ebed",
        "langs": ["#003135", "#0e6f7a", "#964734", "#899ca2"],
    },
}

CARRIAGES = [
    ("01", "DDUC", False),
    ("02", "EYRC", False),
    ("03", "MASK", False),
    ("04", "AR-STD", False),
    ("05", "AQUA", False),
    ("06", "BAHI", False),
    ("07", "REVLYTH", True),
]


def esc(value):
    return html.escape(str(value), quote=True)


def fetch_json(url, token=None, payload=None):
    headers = {
        "User-Agent": "deepgotnochill-cmd-profile-builder",
        "Accept": "application/vnd.github+json",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        print(f"[warn] fetch failed ({url}): {exc}", file=sys.stderr)
        return None


def compute_streaks(weeks):
    days = []
    for week in weeks:
        for d in week.get("contributionDays", []):
            days.append((d.get("date", ""), int(d.get("contributionCount", 0))))
    days.sort(key=lambda pair: pair[0])
    if not days:
        return None, None
    longest = 0
    running = 0
    for _, count in days:
        if count > 0:
            running += 1
            if running > longest:
                longest = running
        else:
            running = 0
    current = 0
    idx = len(days) - 1
    if idx >= 0 and days[idx][1] == 0:
        idx -= 1
    while idx >= 0 and days[idx][1] > 0:
        current += 1
        idx -= 1
    return current, longest


def gather_metrics(owner, token):
    metrics = {
        "contributions": None,
        "streak_cur": None,
        "streak_max": None,
        "repos": None,
        "stars": None,
        "languages": [],
        "scope_note": "public activity",
        "updated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    }

    if token:
        query = (
            "query($login: String!) {"
            "  user(login: $login) {"
            "    contributionsCollection {"
            "      contributionCalendar {"
            "        totalContributions"
            "        weeks { contributionDays { date contributionCount } }"
            "      }"
            "    }"
            "  }"
            "}"
        )
        gql = fetch_json(
            "https://api.github.com/graphql",
            token=token,
            payload={"query": query, "variables": {"login": owner}},
        )
        cal = (
            (gql or {})
            .get("data", {})
            .get("user", {})
            .get("contributionsCollection", {})
            .get("contributionCalendar")
        )
        if cal:
            metrics["contributions"] = int(cal.get("totalContributions", 0))
            cur, mx = compute_streaks(cal.get("weeks", []))
            metrics["streak_cur"] = cur
            metrics["streak_max"] = mx
            if os.environ.get("HAS_CUSTOM_TOKEN") == "1":
                metrics["scope_note"] = "public + private"

    user = fetch_json(f"https://api.github.com/users/{owner}", token=token)
    if user and "public_repos" in user:
        metrics["repos"] = int(user["public_repos"])

    repos = fetch_json(
        f"https://api.github.com/users/{owner}/repos?per_page=100&type=owner&sort=pushed",
        token=token,
    )
    if isinstance(repos, list):
        owned = [r for r in repos if not r.get("fork")]
        metrics["repos"] = len(owned)
        metrics["stars"] = sum(int(r.get("stargazers_count", 0)) for r in owned)

        lang_bytes = {}
        for repo in owned[:15]:
            lang_url = repo.get("languages_url")
            if not lang_url:
                continue
            langs = fetch_json(lang_url, token=token)
            if isinstance(langs, dict):
                for name, byte_count in langs.items():
                    lang_bytes[name] = lang_bytes.get(name, 0) + int(byte_count)

        total_bytes = sum(lang_bytes.values())
        if total_bytes > 0:
            ranked = sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)
            top = ranked[:3]
            other_bytes = sum(v for _, v in ranked[3:])
            items = [(k, (v / total_bytes) * 100.0) for k, v in top]
            if other_bytes > 0:
                items.append(("Other", (other_bytes / total_bytes) * 100.0))
            metrics["languages"] = items

    return metrics


def render_hero(theme_name, p, updated_label):
    sleepers = "".join(
        f'<line x1="{x}" y1="282" x2="{x - 3}" y2="288" stroke="{p["rail"]}" stroke-width="1" opacity="0.55" />'
        for x in range(60, 1145, 18)
    )

    dots = []
    for gx in range(80, 1160, 48):
        for gy in range(72, 232, 40):
            dots.append(f'<circle cx="{gx}" cy="{gy}" r="0.9" fill="{p["grid"]}" />')
    dot_grid = "".join(dots)

    coach_svgs = []
    label_svgs = []
    x = 133
    for idx, code, highlight in CARRIAGES:
        stroke = p["accent"] if highlight else p["rail"]
        win_fill = p["win_active"] if highlight else p["win"]
        win_op = "0.78" if highlight else "0.52"
        coach_svgs.append(
            f'<g>'
            f'  <rect x="{x}" y="238" width="102" height="34" rx="4" fill="{p["bg_alt"]}" stroke="{stroke}" stroke-width="1.15" />'
            f'  <rect x="{x + 9}" y="246" width="18" height="7" rx="1.2" fill="{win_fill}" opacity="{win_op}" />'
            f'  <rect x="{x + 31}" y="246" width="18" height="7" rx="1.2" fill="{win_fill}" opacity="{win_op}" />'
            f'  <rect x="{x + 53}" y="246" width="18" height="7" rx="1.2" fill="{win_fill}" opacity="{win_op}" />'
            f'  <rect x="{x + 75}" y="246" width="18" height="7" rx="1.2" fill="{win_fill}" opacity="{win_op}" />'
            f'  <line x1="{x + 4}" y1="262" x2="{x + 98}" y2="262" stroke="{p["terra"] if highlight else p["border"]}" stroke-width="1.2" />'
            f'  <circle cx="{x + 20}" cy="277" r="4.5" fill="{p["bg"]}" stroke="{p["rail"]}" stroke-width="1.2" />'
            f'  <circle cx="{x + 82}" cy="277" r="4.5" fill="{p["bg"]}" stroke="{p["rail"]}" stroke-width="1.2" />'
            f'  <line x1="{x + 102}" y1="263" x2="{x + 114}" y2="263" stroke="{p["rail"]}" stroke-width="1.2" />'
            f'</g>'
        )
        cx = x + 51
        label_color = p["accent"] if highlight else p["muted"]
        label_svgs.append(
            f'<line x1="{cx}" y1="292" x2="{cx}" y2="298" stroke="{label_color}" stroke-width="1" opacity="0.7" />'
            f'<text x="{cx}" y="313" text-anchor="middle" font-family="ui-monospace,SFMono-Regular,Cascadia Code,Consolas,monospace" font-size="10.5" letter-spacing="1.1" fill="{label_color}">'
            f'<tspan fill="{p["dim"]}">{idx} </tspan>{esc(code)}</text>'
        )
        x += 114

    # Locomotive (08 IITG) facing right toward Guwahati
    lx = 931
    loco_svg = (
        f'<g>'
        f'  <path d="M {lx},238 H {lx + 90} Q {lx + 110},238 {lx + 124},256 L {lx + 136},268 Q {lx + 137},272 {lx + 132},272 H {lx} Z" fill="{p["bg_alt"]}" stroke="{p["accent"]}" stroke-width="1.35" />'
        f'  <path d="M {lx + 76},244 H {lx + 94} L {lx + 111},258 H {lx + 76} Z" fill="{p["win_active"]}" opacity="0.82" />'
        f'  <rect x="{lx + 12}" y="246" width="24" height="7" rx="1.2" fill="{p["win"]}" opacity="0.6" />'
        f'  <rect x="{lx + 42}" y="246" width="24" height="7" rx="1.2" fill="{p["win"]}" opacity="0.6" />'
        f'  <line x1="{lx + 5}" y1="262" x2="{lx + 124}" y2="262" stroke="{p["terra"]}" stroke-width="1.8" />'
        f'  <circle cx="{lx + 24}" cy="277" r="4.8" fill="{p["bg"]}" stroke="{p["accent"]}" stroke-width="1.3" />'
        f'  <circle cx="{lx + 62}" cy="277" r="4.8" fill="{p["bg"]}" stroke="{p["accent"]}" stroke-width="1.3" />'
        f'  <circle cx="{lx + 106}" cy="277" r="4.8" fill="{p["bg"]}" stroke="{p["accent"]}" stroke-width="1.3" />'
        f'  <polygon points="{lx + 134},261 1152,243 1152,279 {lx + 134},267" fill="url(#beam-{theme_name})" />'
        f'  <circle cx="{lx + 133}" cy="264" r="2.2" fill="{p["accent"]}" />'
        f'</g>'
    )
    lcx = lx + 64
    label_svgs.append(
        f'<line x1="{lcx}" y1="292" x2="{lcx}" y2="298" stroke="{p["terra"]}" stroke-width="1.2" />'
        f'<text x="{lcx}" y="313" text-anchor="middle" font-family="ui-monospace,SFMono-Regular,Cascadia Code,Consolas,monospace" font-size="10.5" letter-spacing="1.1" fill="{p["ink"]}">'
        f'<tspan fill="{p["terra"]}">08 </tspan>IITG</text>'
    )

    crosshairs = (
        f'<g stroke="{p["dim"]}" stroke-width="1" opacity="0.45">'
        f'  <path d="M22,18 v8 M18,22 h8" />'
        f'  <path d="M1178,18 v8 M1174,22 h8" />'
        f'  <path d="M22,354 v8 M18,358 h8" />'
        f'  <path d="M1178,354 v8 M1174,358 h8" />'
        f'</g>'
    )

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="380" viewBox="0 0 1200 380" role="img" aria-labelledby="hero-title hero-desc">
  <title id="hero-title">Deep Datta Chaudhury — Deep Express</title>
  <desc id="hero-desc">Minimalist blueprint banner showing the Deep Express route from New Delhi (DDUC) to IIT Guwahati with eight engineering stations.</desc>
  <defs>
    <radialGradient id="ambient-{theme_name}" cx="82%" cy="68%" r="48%">
      <stop offset="0%" stop-color="{p["glow"]}" stop-opacity="0.72" />
      <stop offset="100%" stop-color="{p["bg"]}" stop-opacity="0" />
    </radialGradient>
    <linearGradient id="beam-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{p["accent"]}" stop-opacity="0.28" />
      <stop offset="100%" stop-color="{p["accent"]}" stop-opacity="0" />
    </linearGradient>
    <linearGradient id="pulse-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{p["accent"]}" stop-opacity="0" />
      <stop offset="50%" stop-color="{p["accent"]}" stop-opacity="0.9" />
      <stop offset="100%" stop-color="{p["terra"]}" stop-opacity="0" />
    </linearGradient>
  </defs>
  <style>
    .pulse-dot {{
      animation: breathe 2.8s ease-in-out infinite;
    }}
    .track-pulse {{
      animation: glide 4.6s cubic-bezier(0.45, 0, 0.55, 1) infinite;
    }}
    .train-group {{
      animation: drift 6s ease-in-out infinite;
    }}
    @keyframes breathe {{
      0%, 100% {{ opacity: 1; }}
      50% {{ opacity: 0.35; }}
    }}
    @keyframes glide {{
      0% {{ transform: translateX(-140px); opacity: 0; }}
      15% {{ opacity: 1; }}
      85% {{ opacity: 1; }}
      100% {{ transform: translateX(1160px); opacity: 0; }}
    }}
    @keyframes drift {{
      0%, 100% {{ transform: translateX(0px); }}
      50% {{ transform: translateX(3px); }}
    }}
    @media (prefers-reduced-motion: reduce) {{
      .pulse-dot, .track-pulse, .train-group {{ animation: none !important; }}
    }}
  </style>

  <rect x="1" y="1" width="1198" height="378" rx="14" fill="{p["bg"]}" stroke="{p["border"]}" stroke-width="1" />
  <rect x="1" y="1" width="1198" height="378" rx="14" fill="url(#ambient-{theme_name})" />
  {dot_grid}
  {crosshairs}

  <!-- Top Telemetry Bar -->
  <circle class="pulse-dot" cx="62" cy="30" r="3.4" fill="{p["terra"]}" />
  <text x="74" y="34" font-family="ui-monospace,SFMono-Regular,Cascadia Code,Consolas,monospace" font-size="11" letter-spacing="1.6" fill="{p["muted"]}">DEEP EXPRESS  ·  LINE 01</text>
  <text x="1144" y="34" text-anchor="end" font-family="ui-monospace,SFMono-Regular,Cascadia Code,Consolas,monospace" font-size="11" letter-spacing="1.4" fill="{p["dim"]}">28.6139° N  <tspan fill="{p["muted"]}">NDLS</tspan>  ──────  <tspan fill="{p["muted"]}">GHY</tspan>  26.1445° N</text>
  <line x1="56" y1="48" x2="1144" y2="48" stroke="{p["border"]}" stroke-width="1" />

  <!-- Editorial Headline -->
  <text x="56" y="122" font-family="-apple-system,BlinkMacSystemFont,Inter,Segoe UI,Helvetica,Arial,sans-serif" font-size="48" font-weight="700" letter-spacing="-1.4" fill="{p["ink"]}">Deep Datta Chaudhury</text>
  <text x="56" y="156" font-family="-apple-system,BlinkMacSystemFont,Inter,Segoe UI,Helvetica,Arial,sans-serif" font-size="16" font-weight="400" fill="{p["muted"]}">Electronics (DU) · Data Science &amp; AI (IIT Guwahati) · Systems &amp; AI Developer Tools</text>

  <!-- Subtle Horizon Contours: Delhi geometry left -> Eastern Himalayas right -->
  <path d="M56,282 V248 H74 V232 H88 V248 H108 V282" fill="none" stroke="{p["contour"]}" stroke-width="1" />
  <path d="M770,282 L838,214 L886,252 L946,192 L1018,246 L1068,208 L1144,282" fill="none" stroke="{p["contour"]}" stroke-width="1.1" />
  <path d="M845,282 L908,228 L972,262 L1035,218 L1112,282" fill="none" stroke="{p["contour"]}" stroke-width="0.8" opacity="0.65" />

  <!-- Railway Schematic -->
  {sleepers}
  <line x1="56" y1="282" x2="1144" y2="282" stroke="{p["rail"]}" stroke-width="1.25" />
  <line x1="56" y1="287" x2="1144" y2="287" stroke="{p["border"]}" stroke-width="0.9" />
  <rect class="track-pulse" x="0" y="281" width="120" height="2" rx="1" fill="url(#pulse-{theme_name})" />

  <!-- 8-Unit Articulated Express -->
  <g class="train-group">
    {"".join(coach_svgs)}
    {loco_svg}
  </g>

  <!-- Station / Build Markers -->
  {"".join(label_svgs)}

  <!-- Bottom Meta Line -->
  <line x1="56" y1="334" x2="1144" y2="334" stroke="{p["border"]}" stroke-width="1" />
  <text x="56" y="356" font-family="ui-monospace,SFMono-Regular,Cascadia Code,Consolas,monospace" font-size="10.5" letter-spacing="1.2" fill="{p["dim"]}">PYTHON  ·  TYPESCRIPT  ·  NEXT.JS  ·  FASTAPI  ·  C++  ·  ESP32</text>
  <text x="1144" y="356" text-anchor="end" font-family="ui-monospace,SFMono-Regular,Cascadia Code,Consolas,monospace" font-size="10.5" letter-spacing="1.1" fill="{p["dim"]}">SYNCED {esc(updated_label)}</text>
</svg>
"""


def render_rail(theme_name, p):
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="28" viewBox="0 0 1200 28" role="img" aria-label="Divider rail">
  <defs>
    <linearGradient id="rp-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{p["accent"]}" stop-opacity="0" />
      <stop offset="50%" stop-color="{p["accent"]}" stop-opacity="0.9" />
      <stop offset="100%" stop-color="{p["terra"]}" stop-opacity="0" />
    </linearGradient>
  </defs>
  <style>
    .shuttle {{ animation: run 5.2s linear infinite; }}
    @keyframes run {{
      0% {{ transform: translateX(-110px); opacity: 0; }}
      10% {{ opacity: 1; }}
      90% {{ opacity: 1; }}
      100% {{ transform: translateX(1210px); opacity: 0; }}
    }}
    @media (prefers-reduced-motion: reduce) {{
      .shuttle {{ animation: none !important; opacity: 0; }}
    }}
  </style>
  <line x1="0" y1="14" x2="1200" y2="14" stroke="{p["border"]}" stroke-width="1" />
  <circle cx="8" cy="14" r="2.2" fill="{p["dim"]}" />
  <circle cx="1192" cy="14" r="2.2" fill="{p["terra"]}" />
  <rect class="shuttle" x="0" y="13" width="100" height="2" rx="1" fill="url(#rp-{theme_name})" />
</svg>
"""


def render_telemetry(theme_name, p, m):
    contrib = f'{m["contributions"]:,}' if m["contributions"] is not None else "—"
    streak_sub = (
        f'Streak: {m["streak_cur"]}d · Max: {m["streak_max"]}d'
        if m["streak_cur"] is not None
        else m["scope_note"]
    )
    repos = f'{m["repos"]:,}' if m["repos"] is not None else "—"
    stars = f'{m["stars"]:,}' if m["stars"] is not None else "—"

    bar_x, bar_y, bar_w, bar_h = 912, 74, 240, 8
    rects = []
    legend = []
    if m["languages"]:
        cursor = bar_x
        total_pct = sum(pct for _, pct in m["languages"]) or 100.0
        for i, (name, pct) in enumerate(m["languages"]):
            color = p["langs"][i % len(p["langs"])]
            seg_w = max(2.0, (pct / total_pct) * bar_w)
            if i == len(m["languages"]) - 1:
                seg_w = max(0.0, (bar_x + bar_w) - cursor)
            rects.append(
                f'<rect x="{cursor:.1f}" y="{bar_y}" width="{seg_w:.1f}" height="{bar_h}" fill="{color}" />'
            )
            cursor += seg_w

            col = i % 2
            row = i // 2
            lx = bar_x + col * 124
            ly = 104 + row * 22
            legend.append(
                f'<circle cx="{lx + 4}" cy="{ly - 4}" r="3.2" fill="{color}" />'
                f'<text x="{lx + 12}" y="{ly}" font-family="ui-monospace,SFMono-Regular,Cascadia Code,Consolas,monospace" font-size="11" fill="{p["muted"]}">'
                f'{esc(name)} <tspan fill="{p["ink"]}">{pct:.1f}%</tspan></text>'
            )
    else:
        legend.append(
            f'<text x="{bar_x}" y="106" font-family="ui-monospace,SFMono-Regular,Cascadia Code,Consolas,monospace" font-size="11" fill="{p["dim"]}">Synced on GitHub Actions</text>'
        )

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="156" viewBox="0 0 1200 156" role="img" aria-label="GitHub engineering telemetry">
  <defs>
    <clipPath id="barclip-{theme_name}">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="4" />
    </clipPath>
  </defs>
  <rect x="1" y="1" width="1198" height="154" rx="12" fill="{p["bg"]}" stroke="{p["border"]}" stroke-width="1" />

  <!-- Dividers -->
  <line x1="296" y1="24" x2="296" y2="132" stroke="{p["border"]}" stroke-width="1" />
  <line x1="592" y1="24" x2="592" y2="132" stroke="{p["border"]}" stroke-width="1" />
  <line x1="880" y1="24" x2="880" y2="132" stroke="{p["border"]}" stroke-width="1" />

  <!-- Col 1: Contributions -->
  <text x="36" y="46" font-family="ui-monospace,SFMono-Regular,Cascadia Code,Consolas,monospace" font-size="10.5" letter-spacing="1.4" fill="{p["dim"]}">CONTRIBUTIONS · 1Y</text>
  <text x="36" y="96" font-family="-apple-system,BlinkMacSystemFont,Inter,Segoe UI,Helvetica,Arial,sans-serif" font-size="40" font-weight="700" letter-spacing="-1.2" fill="{p["ink"]}">{esc(contrib)}</text>
  <text x="36" y="124" font-family="ui-monospace,SFMono-Regular,Cascadia Code,Consolas,monospace" font-size="11" fill="{p["muted"]}">{esc(streak_sub)}</text>

  <!-- Col 2: Repos -->
  <text x="332" y="46" font-family="ui-monospace,SFMono-Regular,Cascadia Code,Consolas,monospace" font-size="10.5" letter-spacing="1.4" fill="{p["dim"]}">PUBLIC REPOS</text>
  <text x="332" y="96" font-family="-apple-system,BlinkMacSystemFont,Inter,Segoe UI,Helvetica,Arial,sans-serif" font-size="40" font-weight="700" letter-spacing="-1.2" fill="{p["ink"]}">{esc(repos)}</text>
  <text x="332" y="124" font-family="ui-monospace,SFMono-Regular,Cascadia Code,Consolas,monospace" font-size="11" fill="{p["muted"]}">Non-fork repositories</text>

  <!-- Col 3: Stars -->
  <text x="628" y="46" font-family="ui-monospace,SFMono-Regular,Cascadia Code,Consolas,monospace" font-size="10.5" letter-spacing="1.4" fill="{p["dim"]}">STARS EARNED</text>
  <text x="628" y="96" font-family="-apple-system,BlinkMacSystemFont,Inter,Segoe UI,Helvetica,Arial,sans-serif" font-size="40" font-weight="700" letter-spacing="-1.2" fill="{p["ink"]}">{esc(stars)}</text>
  <text x="628" y="124" font-family="ui-monospace,SFMono-Regular,Cascadia Code,Consolas,monospace" font-size="11" fill="{p["muted"]}">{esc(m["scope_note"])}</text>

  <!-- Col 4: Byte-weighted Languages -->
  <text x="{bar_x}" y="46" font-family="ui-monospace,SFMono-Regular,Cascadia Code,Consolas,monospace" font-size="10.5" letter-spacing="1.4" fill="{p["dim"]}">LANGUAGE BYTES</text>
  <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="4" fill="{p["track_bar"]}" />
  <g clip-path="url(#barclip-{theme_name})">
    {"".join(rects)}
  </g>
  {"".join(legend)}
</svg>
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--owner", required=True)
    parser.add_argument("--out", default="dist")
    args = parser.parse_args()

    out_dir = pathlib.Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    token = os.environ.get("GITHUB_TOKEN") or None

    metrics = gather_metrics(args.owner, token)
    for theme_name, palette in PALETTES.items():
        (out_dir / f"hero-{theme_name}.svg").write_text(
            render_hero(theme_name, palette, metrics["updated"]), encoding="utf-8"
        )
        (out_dir / f"rail-{theme_name}.svg").write_text(
            render_rail(theme_name, palette), encoding="utf-8"
        )
        (out_dir / f"telemetry-{theme_name}.svg").write_text(
            render_telemetry(theme_name, palette, metrics), encoding="utf-8"
        )
    print(f"Generated 6 editorial SVGs in {out_dir}")


if __name__ == "__main__":
    main()