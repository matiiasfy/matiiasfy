#!/usr/bin/env python3
import argparse
import datetime as dt
import json
import os
import sys
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

QUERY = """
query($login: String!) {
  user(login: $login) {
    login
    repositories(ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false, first: 100,
                 orderBy: {field: PUSHED_AT, direction: DESC}) {
      totalCount
      nodes {
        name
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""

THEMES = {
    "light": dict(bg1="#ffffff", bg2="#f6f8fa", border="#d0d7de", text="#1f2328", muted="#59636e",
                  accent="#7c3aed", accent2="#0891b2", tile="#f6f8fa", track="#eaeef2", star="#bf8700"),
    "dark": dict(bg1="#0b0f1a", bg2="#150f2b", border="#30363d", text="#e6edf3", muted="#8b949e",
                 accent="#a78bfa", accent2="#22d3ee", tile="rgba(255,255,255,.05)",
                 track="rgba(255,255,255,.08)", star="#e3b341"),
}
SANS = "'Segoe UI', -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Arial, sans-serif"
MONO = "'SF Mono', 'Cascadia Code', Consolas, 'DejaVu Sans Mono', monospace"

STAR = (
    '<path d="M11.525 2.295a.53.53 0 0 1 .95 0l2.31 4.679a2.12 2.12 0 0 0 1.595 1.16l5.166.756a.53.53 0 0 1 '
    '.294.904l-3.736 3.638a2.12 2.12 0 0 0-.611 1.878l.882 5.14a.53.53 0 0 1-.771.56l-4.618-2.428a2.12 2.12 0 0 '
    '0-1.973 0L6.396 21.01a.53.53 0 0 1-.77-.56l.881-5.139a2.12 2.12 0 0 0-.611-1.879L2.16 9.795a.53.53 0 0 1 '
    '.294-.906l5.165-.755a2.12 2.12 0 0 0 1.597-1.16z"/>'
)
SPARKLES = (
    '<path d="M11.017 2.814a1 1 0 0 1 1.966 0l1.051 5.558a2 2 0 0 0 1.594 1.594l5.558 1.051a1 1 0 0 1 0 1.966'
    'l-5.558 1.051a2 2 0 0 0-1.594 1.594l-1.051 5.558a1 1 0 0 1-1.966 0l-1.051-5.558a2 2 0 0 0-1.594-1.594'
    'l-5.558-1.051a1 1 0 0 1 0-1.966l5.558-1.051a2 2 0 0 0 1.594-1.594z"/>'
    '<path d="M20 2v4"/><path d="M22 4h-4"/><circle cx="4" cy="20" r="2"/>'
)


def icon(shapes: str, x: float, y: float, size: float, stroke: str) -> str:
    return (
        f'<g transform="translate({x} {y}) scale({size / 24:g})" fill="none" stroke="{stroke}" '
        f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{shapes}</g>'
    )


def fetch(login: str) -> dict:
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("GITHUB_TOKEN não definido")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "profile-stats-card"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        payload = json.load(r)
    if payload.get("errors") or not payload.get("data", {}).get("user"):
        sys.exit(f"Erro da API: {payload.get('errors')}")
    return payload["data"]["user"]


def summarize(user: dict, today: dt.date) -> dict:
    repos = user["repositories"]
    stars = sum(n["stargazerCount"] for n in repos["nodes"])

    langs: dict[str, list] = {}
    for n in repos["nodes"]:
        if n.get("name", "").lower() == user["login"].lower():
            continue
        for e in n["languages"]["edges"]:
            name = e["node"]["name"]
            entry = langs.setdefault(name, [0, e["node"]["color"] or "#8b949e"])
            entry[0] += e["size"]
    total = sum(v[0] for v in langs.values()) or 1
    top = sorted(langs.items(), key=lambda kv: kv[1][0], reverse=True)[:5]
    top_langs = [(name, color, size / total) for name, (size, color) in top]

    cal = user["contributionsCollection"]["contributionCalendar"]
    days = sorted(
        (dt.date.fromisoformat(d["date"]), d["contributionCount"])
        for w in cal["weeks"] for d in w["contributionDays"]
    )
    days = [(d, c) for d, c in days if d <= today]

    longest = run = 0
    for _, c in days:
        run = run + 1 if c > 0 else 0
        longest = max(longest, run)

    current = 0
    seq = list(reversed(days))
    if seq and seq[0][1] == 0:
        seq = seq[1:]
    for _, c in seq:
        if c == 0:
            break
        current += 1

    return dict(contrib=cal["totalContributions"], current=current, longest=longest,
                repos=repos["totalCount"], stars=stars, langs=top_langs)


def fmt(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def card(s: dict, login: str, theme: str) -> str:
    t = THEMES[theme]
    W, H = 900, 300

    tiles = [
        ("Contribuições", "no último ano", s["contrib"], t["accent"]),
        ("Sequência atual", "dias seguidos", s["current"], t["accent2"]),
        ("Maior sequência", "dias seguidos", s["longest"], t["accent"]),
        ("Repositórios", "públicos", s["repos"], t["accent2"]),
    ]
    tile_svg = []
    tw, th, gap = 232, 86, 14
    for i, (label, sub, val, color) in enumerate(tiles):
        x = 28 + (i % 2) * (tw + gap)
        y = 78 + (i // 2) * (th + gap)
        extra = ""
        if i == 3:
            extra = (
                f'<text x="{x + tw - 40}" y="{y + 40}" class="stars" text-anchor="end">{fmt(s["stars"])}</text>'
                + icon(STAR, x + tw - 36, y + 25, 18, t["star"])
            )
        tile_svg.append(f"""
    <g class="in" style="animation-delay:{0.1 + i * 0.1:.1f}s">
      <rect x="{x}" y="{y}" width="{tw}" height="{th}" rx="14" fill="{t['tile']}" stroke="{t['border']}" stroke-opacity=".6"/>
      <rect x="{x}" y="{y + 18}" width="4" height="{th - 36}" rx="2" fill="{color}"/>
      <text x="{x + 22}" y="{y + 44}" class="num" fill="{color}">{fmt(val)}</text>
      <text x="{x + 22}" y="{y + 66}" class="lbl">{escape(label)} <tspan class="sub">{escape(sub)}</tspan></text>
      {extra}
    </g>""")

    lx, ly, lw = 540, 78, 332
    lang_svg = [f'<text x="{lx}" y="{ly + 12}" class="h2">Linguagens mais usadas</text>']
    if s["langs"]:
        acc = 0.0
        lang_svg.append(f'<clipPath id="bar"><rect x="{lx}" y="{ly + 30}" width="{lw}" height="12" rx="6"/></clipPath>')
        segs = []
        for name, color, frac in s["langs"]:
            segs.append(f'<rect x="{lx + lw * acc:.1f}" y="{ly + 30}" width="{lw * frac + 0.5:.1f}" height="12" fill="{color}"/>')
            acc += frac
        lang_svg.append(f'<rect x="{lx}" y="{ly + 30}" width="{lw}" height="12" rx="6" fill="{t["track"]}"/>')
        lang_svg.append(f'<g clip-path="url(#bar)" class="grow">{"".join(segs)}</g>')
        for i, (name, color, frac) in enumerate(s["langs"]):
            y = ly + 74 + i * 25
            lang_svg.append(
                f'<g class="in" style="animation-delay:{0.3 + i * 0.08:.2f}s">'
                f'<circle cx="{lx + 6}" cy="{y - 5}" r="6" fill="{color}"/>'
                f'<text x="{lx + 22}" y="{y}" class="lang">{escape(name)}</text>'
                f'<text x="{lx + lw}" y="{y}" class="pct" text-anchor="end">{frac * 100:.1f}%</text></g>'
            )
    else:
        lang_svg.append(f'<rect x="{lx}" y="{ly + 30}" width="{lw}" height="12" rx="6" fill="{t["track"]}"/>')
        lang_svg.append(icon(SPARKLES, lx, ly + 66, 20, t["accent"]))
        lang_svg.append(f'<text x="{lx + 32}" y="{ly + 82}" class="lang muted">Aparece aqui assim que você</text>')
        lang_svg.append(f'<text x="{lx + 32}" y="{ly + 106}" class="lang muted">publicar seus primeiros repositórios</text>')

    updated = dt.date.today().strftime("%d/%m/%Y")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Estatísticas de {escape(login)} no GitHub">
  <title>Estatísticas de {escape(login)} no GitHub</title>
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{t['bg1']}"/><stop offset="1" stop-color="{t['bg2']}"/>
    </linearGradient>
    <style>
      .h1 {{ font: 700 22px {SANS}; fill: {t['text']}; }}
      .h2 {{ font: 600 15px {SANS}; fill: {t['text']}; }}
      .at {{ font: 500 15px {MONO}; fill: {t['accent']}; }}
      .num {{ font: 800 30px {SANS}; }}
      .lbl {{ font: 600 13px {SANS}; fill: {t['text']}; }}
      .sub, .muted {{ font-weight: 400; fill: {t['muted']}; }}
      .stars {{ font: 600 15px {SANS}; fill: {t['muted']}; }}
      .lang {{ font: 500 14px {SANS}; fill: {t['text']}; }}
      .pct {{ font: 500 13px {MONO}; fill: {t['muted']}; }}
      .foot {{ font: 400 11px {MONO}; fill: {t['muted']}; }}
      .in {{ animation: in .7s cubic-bezier(.2,.7,.2,1) both; }}
      .grow {{ transform-origin: {lx}px 0; animation: grow 1.1s cubic-bezier(.2,.7,.2,1) .2s both; }}
      @keyframes in {{ from {{ opacity: 0; transform: translateY(8px); }} to {{ opacity: 1; transform: none; }} }}
      @keyframes grow {{ from {{ transform: scaleX(0); }} to {{ transform: scaleX(1); }} }}
      @media (prefers-reduced-motion: reduce) {{ .in, .grow {{ animation: none; }} }}
    </style>
  </defs>
  <rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="18" fill="url(#bg)" stroke="{t['border']}"/>
  <text x="28" y="46" class="h1">Estatísticas no GitHub</text>
  <text x="{W - 28}" y="46" class="at" text-anchor="end">@{escape(login)}</text>
  <line x1="510" y1="84" x2="510" y2="{H - 34}" stroke="{t['border']}" stroke-opacity=".7"/>
  {"".join(tile_svg)}
  {"".join(lang_svg)}
  <text x="{W - 28}" y="{H - 12}" class="foot" text-anchor="end">atualizado em {updated}</text>
</svg>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", required=True)
    ap.add_argument("--out", default="dist")
    ap.add_argument("--sample")
    a = ap.parse_args()

    user = json.loads(Path(a.sample).read_text()) if a.sample else fetch(a.user)
    stats = summarize(user, dt.date.today())
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "stats.svg").write_text(card(stats, a.user, "light"), encoding="utf-8")
    (out / "stats-dark.svg").write_text(card(stats, a.user, "dark"), encoding="utf-8")
    print(json.dumps({k: v for k, v in stats.items() if k != "langs"}), [l[0] for l in stats["langs"]])


if __name__ == "__main__":
    main()
