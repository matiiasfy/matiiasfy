#!/usr/bin/env python3
"""Gera assets/banner.svg e assets/footer.svg.

Para mudar os textos do banner, edite NAME, GREETING e LINES abaixo e rode:
    python3 scripts/make_banner.py
"""
from pathlib import Path
from xml.sax.saxutils import escape

NAME = "matiiasfy"
GREETING = "olá, eu sou"
LINES = [
    "Dev Backend & Full-stack",
    "JavaScript · TypeScript · Python",
    "construindo APIs e apps web",
    "sempre aprendendo algo novo",
]

W, H = 1200, 340
MONO = "'SF Mono', 'Cascadia Code', Consolas, 'DejaVu Sans Mono', 'Courier New', monospace"
SANS = "'Segoe UI', -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Arial, sans-serif"

# Linha que "digita": posição e métricas (textLength fixa a largura em qualquer fonte)
TYPE_X, TYPE_Y, TYPE_SIZE = 116, 262, 28
CHAR_W = TYPE_SIZE * 0.6
T_TYPE, T_HOLD, T_DEL, T_GAP = 0.075, 1.8, 0.03, 0.45

ROOT = Path(__file__).resolve().parent.parent


def typing_timeline():
    """Lista de eventos (tempo, índice da linha, nº de caracteres visíveis)."""
    events, t = [], 0.0
    for i, line in enumerate(LINES):
        n = len(line)
        for k in range(1, n + 1):  # digitando
            events.append((t, i, k))
            t += T_TYPE
        t += T_HOLD
        for k in range(n - 1, -1, -1):  # apagando
            events.append((t, i, k))
            t += T_DEL
        t += T_GAP
    return events, t


def discrete_anim(attr, points, total, base=0.0):
    """<animate> discreto a partir de [(tempo, valor)] já ordenados."""
    times, values = [0.0], [base]
    for tm, v in points:
        frac = round(tm / total, 5)
        if frac <= times[-1]:
            values[-1] = v
            continue
        times.append(frac)
        values.append(v)
    return (
        f'<animate attributeName="{attr}" dur="{total:.2f}s" repeatCount="indefinite" '
        f'calcMode="discrete" keyTimes="{";".join(f"{x:g}" for x in times)}" '
        f'values="{";".join(f"{v:g}" for v in values)}"/>'
    )


def banner():
    events, total = typing_timeline()

    typed = []
    for i, line in enumerate(LINES):
        pts = [(t, round(k * CHAR_W, 1)) for t, li, k in events if li == i]
        typed.append(
            f'<clipPath id="tc{i}"><rect x="{TYPE_X}" y="{TYPE_Y - 34}" height="48" width="0">'
            f"{discrete_anim('width', pts, total)}</rect></clipPath>"
            f'<text x="{TYPE_X}" y="{TYPE_Y}" clip-path="url(#tc{i})" class="type" '
            f'textLength="{len(line) * CHAR_W:.1f}" lengthAdjust="spacingAndGlyphs">{escape(line)}</text>'
        )
    cursor_pts = [(t, round(TYPE_X + 2 + k * CHAR_W, 1)) for t, _, k in events]
    cursor = (
        f'<rect class="cursor" x="{TYPE_X + 2}" y="{TYPE_Y - 24}" width="3" height="30" rx="1.5">'
        f"{discrete_anim('x', cursor_pts, total, TYPE_X + 2)}"
        '<animate attributeName="opacity" values="1;0" dur="1s" calcMode="discrete" repeatCount="indefinite"/>'
        "</rect>"
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{escape(NAME)} — {escape(LINES[0])}">
  <title>{escape(NAME)} — {escape(LINES[0])}</title>
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#070b16"/>
      <stop offset=".55" stop-color="#110c26"/>
      <stop offset="1" stop-color="#1b0a2c"/>
    </linearGradient>
    <linearGradient id="title" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="#ffffff"/>
      <stop offset=".5" stop-color="#c4b5fd"/>
      <stop offset="1" stop-color="#67e8f9">
        <animate attributeName="stop-color" values="#67e8f9;#f0abfc;#67e8f9" dur="8s" repeatCount="indefinite"/>
      </stop>
    </linearGradient>
    <linearGradient id="glyph" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#a78bfa"/>
      <stop offset="1" stop-color="#22d3ee"/>
    </linearGradient>
    <pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">
      <path d="M40 0H0V40" fill="none" stroke="#ffffff" stroke-opacity=".045" stroke-width="1"/>
    </pattern>
    <radialGradient id="fade" cx=".5" cy=".45" r=".75">
      <stop offset="0" stop-color="#fff"/>
      <stop offset="1" stop-color="#fff" stop-opacity="0"/>
    </radialGradient>
    <mask id="gridMask"><rect width="{W}" height="{H}" fill="url(#fade)"/></mask>
    <filter id="blur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="70"/></filter>
    <clipPath id="card"><rect width="{W}" height="{H}" rx="26"/></clipPath>
    <style>
      .hello {{ font: 500 22px {MONO}; fill: #a5b4fc; letter-spacing: 3px; }}
      .name  {{ font: 800 104px {SANS}; fill: url(#title); letter-spacing: -2px; }}
      .type  {{ font: 500 {TYPE_SIZE}px {MONO}; fill: #e2e8f0; }}
      .prompt {{ font: 700 {TYPE_SIZE}px {MONO}; fill: #22d3ee; }}
      .cursor {{ fill: #22d3ee; }}
      .tag   {{ font: 600 15px {MONO}; fill: #94a3b8; letter-spacing: 2px; }}
      .fadein {{ animation: up .9s cubic-bezier(.2,.7,.2,1) both; }}
      .d1 {{ animation-delay: .15s; }} .d2 {{ animation-delay: .35s; }} .d3 {{ animation-delay: .55s; }}
      @keyframes up {{ from {{ opacity: 0; transform: translateY(14px); }} to {{ opacity: 1; transform: none; }} }}
      @media (prefers-reduced-motion: reduce) {{ .fadein {{ animation: none; }} }}
    </style>
  </defs>

  <g clip-path="url(#card)">
    <rect width="{W}" height="{H}" fill="url(#bg)"/>
    <g filter="url(#blur)" opacity=".75">
      <circle r="190" fill="#7c3aed">
        <animate attributeName="cx" values="980;860;1010;980" dur="18s" repeatCount="indefinite"/>
        <animate attributeName="cy" values="60;150;110;60" dur="18s" repeatCount="indefinite"/>
      </circle>
      <circle r="150" fill="#0891b2">
        <animate attributeName="cx" values="1120;1000;1140;1120" dur="14s" repeatCount="indefinite"/>
        <animate attributeName="cy" values="300;240;200;300" dur="14s" repeatCount="indefinite"/>
      </circle>
      <circle r="130" fill="#db2777" opacity=".7">
        <animate attributeName="cx" values="120;260;160;120" dur="20s" repeatCount="indefinite"/>
        <animate attributeName="cy" values="360;330;390;360" dur="20s" repeatCount="indefinite"/>
      </circle>
    </g>
    <rect width="{W}" height="{H}" fill="url(#grid)" mask="url(#gridMask)"/>

    <!-- barra de janela -->
    <g transform="translate(36 34)">
      <circle r="7" fill="#ff5f57"/><circle cx="24" r="7" fill="#febc2e"/><circle cx="48" r="7" fill="#28c840"/>
    </g>
    <text x="{W - 36}" y="40" text-anchor="end" class="tag">~/{escape(NAME)}</text>

    <!-- símbolo decorativo -->
    <g transform="translate(985 182)" opacity=".9">
      <animateTransform attributeName="transform" type="translate" values="985 182;985 170;985 182" dur="6s" repeatCount="indefinite"/>
      <g fill="none" stroke="url(#glyph)" stroke-width="14" stroke-linecap="round" stroke-linejoin="round">
        <path d="M-70 -55 L-130 0 L-70 55"/>
        <path d="M70 -55 L130 0 L70 55"/>
        <path d="M28 -78 L-28 78"/>
      </g>
    </g>

    <text x="80" y="104" class="hello fadein">{escape(GREETING)}</text>
    <text x="74" y="202" class="name fadein d1">{escape(NAME)}</text>
    <g class="fadein d2">
      <text x="80" y="{TYPE_Y}" class="prompt">❯</text>
      {"".join(typed)}
      {cursor}
    </g>
  </g>
  <rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="26" fill="none" stroke="#ffffff" stroke-opacity=".08"/>
</svg>
"""


def footer():
    w, h = 1200, 120

    def wave(y, amp, phase):
        # caminho de onda suave que cobre a largura toda
        pts = []
        step = w / 4
        for i in range(5):
            x = i * step
            dy = amp if (i + phase) % 2 == 0 else -amp
            pts.append((x, y + dy))
        d = f"M0 {h} L0 {pts[0][1]:.1f} "
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            cx = (x0 + x1) / 2
            d += f"C{cx:.1f} {y0:.1f} {cx:.1f} {y1:.1f} {x1:.1f} {y1:.1f} "
        return d + f"L{w} {h} Z"

    a1, b1 = wave(52, 14, 0), wave(52, 14, 1)
    a2, b2 = wave(70, 10, 1), wave(70, 10, 0)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="obrigado pela visita">
  <title>obrigado pela visita</title>
  <defs>
    <linearGradient id="fw" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="#7c3aed"/><stop offset=".5" stop-color="#db2777"/><stop offset="1" stop-color="#0891b2"/>
    </linearGradient>
  </defs>
  <path fill="url(#fw)" opacity=".45" d="{a1}">
    <animate attributeName="d" dur="9s" repeatCount="indefinite" values="{a1};{b1};{a1}"/>
  </path>
  <path fill="url(#fw)" d="{a2}">
    <animate attributeName="d" dur="7s" repeatCount="indefinite" values="{a2};{b2};{a2}"/>
  </path>
  <text x="{w / 2}" y="104" text-anchor="middle" fill="#ffffff" style="font: 600 18px {MONO}; letter-spacing: 3px;">obrigado pela visita ✦</text>
</svg>
"""


if __name__ == "__main__":
    (ROOT / "assets").mkdir(exist_ok=True)
    (ROOT / "assets" / "banner.svg").write_text(banner(), encoding="utf-8")
    (ROOT / "assets" / "footer.svg").write_text(footer(), encoding="utf-8")
    print("assets/banner.svg e assets/footer.svg gerados")
