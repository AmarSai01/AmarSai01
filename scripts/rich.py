"""Richer animated cards: orbit header, Training Run contribution graph, project cards.

Usage: python rich.py OUT_DIR data.json avatar.png
Every animation is CSS or SMIL inside the SVG, so it plays inside GitHub's <img>.
Letters "type" by growing from font-size 0 (size 0 takes no space, so the cursor
always sits after the last typed letter, whatever font the viewer has).
"""
import base64
import datetime as dt
import html
import io
import json
import math
import os
import random
import sys

from PIL import Image, ImageFilter

OUT, DATA, AVATAR = sys.argv[1], sys.argv[2], sys.argv[3]
F = "'Segoe UI Variable Display','Segoe UI',system-ui,-apple-system,Helvetica,Arial,sans-serif"
M = "ui-monospace,'Cascadia Code',Consolas,Menlo,monospace"
INK, MUTE, DIM, CARD = "#F2EEFF", "#A59EC0", "#6E678A", "#0A0814"
VIO, PINK, BLUE, MINT = "#8B5CF6", "#FF4FD8", "#4F7DFF", "#34D399"
RAMP = ["#1A1530", "#3B2A7A", "#6E46E0", "#B45CF0", "#FF6FDC"]
e = html.escape
REDUCED = "@media (prefers-reduced-motion: reduce){"

data = json.load(open(DATA))["data"]["user"]
cal = data["contributionsCollection"]["contributionCalendar"]
weeks = cal["weeks"]
days = [d for w in weeks for d in w["contributionDays"]]
TOTAL = cal["totalContributions"]
REPOS = data["publicRepos"]["totalCount"]  # public only; languages also count private repos


HERE = os.path.dirname(os.path.abspath(__file__))
ICONS = json.load(open(os.path.join(HERE, "icons.json")))  # Simple Icons (CC0)
NAME = json.load(open(os.path.join(HERE, "name_paths.json")))  # name drawn in Clash Display as outlines


def brand(slug):
    h = ICONS[slug]["hex"]
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return INK if (0.299 * r + 0.587 * g + 0.114 * b) < 70 else "#" + h  # near-black logos -> light


def icon(slug, x, y, size, color=None):
    return (f'<g transform="translate({x:.1f} {y:.1f}) scale({size / 24:.4f})">'
            f'<path d="{ICONS[slug]["d"]}" fill="{color or brand(slug)}"/></g>')


SLUG = {"Python": "python", "TensorFlow": "tensorflow", "React": "react", "FastAPI": "fastapi", "PostgreSQL": "postgresql",
        "Supabase": "supabase", "scikit-learn": "scikitlearn", "Vercel": "vercel", "Keras": "keras", "Tailwind": "tailwindcss",
        "TypeScript": "typescript", "JavaScript": "javascript", "Gemini": "googlegemini"}


def save(name, svg):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"  {name:28s} {len(svg) // 1024} KB")


def frame(w, h, body, css, label, glow=VIO):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{e(label)}">'
            f'<style>{css}</style>'
            f'<defs><radialGradient id="glow" cx="0" cy="0" r="1"><stop offset="0" stop-color="{glow}" stop-opacity="0.2"/><stop offset="1" stop-color="{glow}" stop-opacity="0"/></radialGradient>'
            '<linearGradient id="edge" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#C4A8FF" stop-opacity="0.4"/><stop offset="0.5" stop-color="#ffffff" stop-opacity="0.05"/><stop offset="1" stop-color="#FF4FD8" stop-opacity="0.3"/></linearGradient></defs>'
            f'<rect width="{w}" height="{h}" rx="22" fill="{CARD}"/><rect width="{w}" height="{h}" rx="22" fill="url(#glow)"/>'
            f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="21" fill="none" stroke="url(#edge)" stroke-width="1.5"/>'
            f'{body}</svg>')


def typed(text, x, y, size, color, t_on, t_off, D, step, cls, font=M, weight=400):
    """A line that types itself between t_on and t_off (seconds) in a D-second loop."""
    kt = lambda t: f"{max(0.0, min(1.0, t / D)):.4f}"
    chunks = []
    for ch in text:
        if ch == " " and chunks:
            chunks[-1] += ch
        else:
            chunks.append(ch)
    spans, t = "", t_on
    for c in chunks:
        spans += (f'<tspan font-size="0">{e(c)}<animate attributeName="font-size" values="0;{size};0" '
                  f'keyTimes="0;{kt(t)};{kt(t_off)}" dur="{D}s" calcMode="discrete" repeatCount="indefinite"/></tspan>')
        t += step
    spans += (f'<tspan class="cur" font-size="0" fill="{PINK}">▍<animate attributeName="font-size" values="0;{size};0" '
              f'keyTimes="0;{kt(t_on)};{kt(t_off)}" dur="{D}s" calcMode="discrete" repeatCount="indefinite"/></tspan>')
    return (f'<text class="{cls}" x="{x}" y="{y}" font-family="{font}" font-weight="{weight}" fill="{color}" '
            f'xml:space="preserve">{spans}</text>')


# ───────────────────────── MASCOT ─────────────────────────
FOOT = json.load(open(os.path.join(HERE, "footer_paths.json")))  # footer line drawn in Clash Display as outlines


def mascot(uid, cx, cy, r, eyes_kf, dur, blink_kf=None, extra_css=""):
    """Our aurora ball character: marbled violet body, two capsule eyes that roam and blink.
    eyes_kf: CSS keyframe steps for the eyes (translate in px); blink_kf: steps for scaleY."""
    ew, eh = r * .13, r * .36
    eyes = "".join(f'<rect x="{cx + dx - ew / 2:.1f}" y="{cy - r * .12 - eh / 2:.1f}" width="{ew:.1f}" height="{eh:.1f}" rx="{ew / 2:.1f}" fill="#FAFAFA"/>'
                   for dx in (-r * .22, r * .22))
    blink_kf = blink_kf or "0%,90%,96%,100%{transform:scaleY(1)}93%{transform:scaleY(.1)}"
    svg = (f'<defs><clipPath id="mc{uid}"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>'
           f'<radialGradient id="mb{uid}" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="#9B7BFF"/><stop offset=".6" stop-color="#6D4AE8"/><stop offset="1" stop-color="#3E2A9E"/></radialGradient>'
           f'<filter id="mf{uid}" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="{r * .22:.1f}"/></filter></defs>'
           f'<g class="pk{uid}"><g class="bob{uid}">'
           f'<circle cx="{cx}" cy="{cy + r * .9:.1f}" r="{r * .9:.1f}" fill="{PINK}" fill-opacity=".10" filter="url(#mf{uid})"/>'
           f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#mb{uid})"/>'
           f'<g clip-path="url(#mc{uid})"><g class="sw{uid}">'
           f'<circle cx="{cx - r * .45:.1f}" cy="{cy + r * .35:.1f}" r="{r * .62:.1f}" fill="{PINK}" fill-opacity=".75" filter="url(#mf{uid})"/>'
           f'<circle cx="{cx + r * .5:.1f}" cy="{cy - r * .3:.1f}" r="{r * .55:.1f}" fill="#5EEAD4" fill-opacity=".55" filter="url(#mf{uid})"/>'
           f'<circle cx="{cx + r * .2:.1f}" cy="{cy + r * .6:.1f}" r="{r * .45:.1f}" fill="{BLUE}" fill-opacity=".6" filter="url(#mf{uid})"/></g></g>'
           f'<ellipse cx="{cx - r * .35:.1f}" cy="{cy - r * .48:.1f}" rx="{r * .3:.1f}" ry="{r * .16:.1f}" fill="#fff" fill-opacity=".22" transform="rotate(-30 {cx - r * .35:.1f} {cy - r * .48:.1f})"/>'
           f'<g class="ey{uid}"><g class="bl{uid}">{eyes}</g></g></g></g>')
    css = (f".sw{uid}{{transform-box:view-box;transform-origin:{cx}px {cy}px;animation:sw{uid} 9s linear infinite}}@keyframes sw{uid}{{to{{transform:rotate(360deg)}}}}"
           f".bob{uid}{{animation:bob{uid} 3.2s ease-in-out infinite}}@keyframes bob{uid}{{50%{{transform:translateY(-{r * .1:.1f}px)}}}}"
           f".ey{uid}{{animation:ey{uid} {dur}s infinite}}@keyframes ey{uid}{{{eyes_kf}}}"
           f".bl{uid}{{transform-box:fill-box;transform-origin:center;animation:bl{uid} {dur}s infinite}}@keyframes bl{uid}{{{blink_kf}}}"
           + extra_css
           + REDUCED + f".sw{uid},.bob{uid},.ey{uid},.bl{uid},.pk{uid}{{animation:none}}}}")
    return svg, css


def footer():
    W, H = 1000, 170
    m_svg, m_css = mascot("f", 104, 86, 46,
                          "0%,8%{transform:none}14%,40%{transform:translate(9px,-1px)}48%,62%{transform:translate(9px,7px)}70%,100%{transform:none}",
                          8, "0%,84%,90%,100%{transform:scaleY(1)}87%{transform:scaleY(.1)}")
    body = (m_svg
            + f'<g class="rise" style="animation-delay:.2s"><path transform="translate(192 84)" d="{FOOT["Thanks for stopping by."]["d"]}" fill="url(#fname)"/></g>'
            + f'<text x="194" y="120" font-family="{F}" font-size="17" fill="{MUTE}" class="rise" style="animation-delay:.4s">Let’s build something together. Find me on LinkedIn or drop an email.</text>'
            + f'<defs><linearGradient id="fname" gradientUnits="userSpaceOnUse" x1="192" y1="0" x2="660" y2="0"><stop offset="0" stop-color="#FFFFFF"/><stop offset="1" stop-color="#E3C4FF"/></linearGradient></defs>')
    css = (".chipdot{animation:chipd 2.4s ease-in-out infinite}@keyframes chipd{0%,100%{opacity:.15}50%{opacity:.6}}"
           ".rise{opacity:0;animation:rise .8s cubic-bezier(.16,1,.3,1) forwards}@keyframes rise{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}"
           + m_css + REDUCED + ".rise{animation:none;opacity:1}}")
    save("footer.svg", frame(W, H, body, css, "Thanks for stopping by. Let’s build something together."))


# ───────────────────────── HEADER ─────────────────────────
def analyzer(variant, cx, cy, R, D):
    """Overlay that 'analyses' the photo once the dots have formed it (about 42%-82% of the loop)."""
    if not variant:
        return "", ""
    k = R * 2 / 300                      # photo crop is 300 px wide
    P = lambda x, y: (cx - R + x * k, cy - R + y * k)
    x1, y1 = P(100, 62); x2, y2 = P(205, 170)
    css = (f".az{{opacity:0;animation:az {D}s ease infinite}}@keyframes az{{0%,41%{{opacity:0}}44%,80%{{opacity:1}}83%,100%{{opacity:0}}}}"
           "@media (prefers-reduced-motion: reduce){.az{display:none}}")
    out = ""
    if variant == "pulse":
        # a dot appears at the centre, grows into a scanning circle over the whole photo, then confirms
        kt = lambda *v: ";".join(f"{x:.3f}" for x in v)
        anim = lambda attr, vals, times: (f'<animate attributeName="{attr}" values="{vals}" keyTimes="{times}" '
                                          f'dur="{D}s" repeatCount="indefinite"/>')
        T = kt(0, .40, .41, .44, .62, .645, .67, .70, 1)
        grow = anim("r", f"0;0;3.5;3.5;{R};{R};{R};{R};{R}", T)
        out += (f'<defs><pattern id="azgrid" width="7" height="7" patternUnits="userSpaceOnUse">'
                f'<circle cx="3.5" cy="3.5" r=".9" fill="#E9D5FF"/></pattern>'
                f'<clipPath id="azclip"><circle cx="{cx}" cy="{cy}" r="0">{grow}</circle></clipPath>'
                f'<radialGradient id="azfill"><stop offset=".55" stop-color="{VIO}" stop-opacity="0"/>'
                f'<stop offset="1" stop-color="{PINK}" stop-opacity=".28"/></radialGradient></defs>'
                # scanned area: soft tint plus a fine dot grid, inside the growing circle
                f'<g clip-path="url(#azclip)" opacity="0">{anim("opacity", "0;0;1;1;1;.6;0;0;0", T)}'
                f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="url(#azfill)"/>'
                f'<rect x="{cx - R}" y="{cy - R}" width="{2 * R}" height="{2 * R}" fill="url(#azgrid)" opacity=".35"/></g>'
                # the edge of the scan: a bright ring that grows from the dot, flashes when it reaches the edge
                f'<circle cx="{cx}" cy="{cy}" r="0" fill="none" stroke="#F5D0FE" stroke-width="2" opacity="0">{grow}'
                f'{anim("opacity", "0;0;1;1;1;1;0;0;0", T)}{anim("stroke-width", "2;2;2;2;2;5;2;2;2", T)}</circle>'
                # the starting dot, with a short pulse before it grows
                f'<circle cx="{cx}" cy="{cy}" r="0" fill="#FFFFFF">'
                f'{anim("r", "0;0;4;6;3;0;0", kt(0, .40, .41, .425, .44, .46, 1))}</circle>'
                f'<circle cx="{cx}" cy="{cy}" r="0" fill="none" stroke="#FFFFFF" stroke-width="1.5">'
                f'{anim("r", "0;0;4;16;16", kt(0, .41, .415, .44, 1))}{anim("opacity", "0;0;1;0;0", kt(0, .41, .415, .44, 1))}</circle>')
        css = "@media (prefers-reduced-motion: reduce){.az{display:none}}"
        return f'<g class="az">{out}</g>', css
    if variant in ("box", "readout"):
        L = 13
        corners = (f"M{x1} {y1 + L}V{y1}H{x1 + L} M{x2 - L} {y1}H{x2}V{y1 + L} "
                   f"M{x2} {y2 - L}V{y2}H{x2 - L} M{x1 + L} {y2}H{x1}V{y2 - L}")
        tag = "data_scientist · 0.99"
        tw = len(tag) * 6.7 + 14
        out += (f'<path d="{corners}" fill="none" stroke="{PINK}" stroke-width="2.2" stroke-linecap="round"/>'
                f'<rect x="{x1 + 4:.1f}" y="{y1 + 4:.1f}" width="{x2 - x1 - 8:.1f}" height="{y2 - y1 - 8:.1f}" fill="{PINK}" fill-opacity=".06"/>'
                f'<g class="scan"><rect x="{x1:.1f}" y="{y1:.1f}" width="{x2 - x1:.1f}" height="2" fill="{PINK}"/>'
                f'<rect x="{x1:.1f}" y="{y1 - 14:.1f}" width="{x2 - x1:.1f}" height="14" fill="url(#scanfade)"/></g>'
                f'<g class="azl"><rect x="{x1:.1f}" y="{y1 - 22:.1f}" width="{tw:.1f}" height="18" rx="4" fill="{PINK}"/>'
                f'<text x="{x1 + 7:.1f}" y="{y1 - 9:.1f}" font-family="{M}" font-size="11" font-weight="700" fill="#1A0620">{e(tag)}</text></g>')
        css += (f".scan{{animation:scan {D}s ease-in-out infinite}}@keyframes scan{{0%,44%{{transform:translateY(0);opacity:1}}"
                f"58%{{transform:translateY({y2 - y1:.0f}px);opacity:1}}60%,100%{{transform:translateY({y2 - y1:.0f}px);opacity:0}}}}"
                f".azl{{opacity:0;animation:azl {D}s ease infinite}}@keyframes azl{{0%,47%{{opacity:0}}50%,100%{{opacity:1}}}}")
    if variant == "mesh":
        pts = [P(*q) for q in [(130, 100), (172, 100), (122, 90), (138, 88), (164, 88), (180, 90), (151, 104), (150, 122),
                                (136, 136), (151, 140), (166, 136), (106, 118), (118, 150), (151, 166), (184, 150), (197, 118)]]
        lines = [(11, 12), (12, 13), (13, 14), (14, 15), (2, 3), (4, 5), (3, 6), (6, 4), (6, 7), (7, 9), (8, 9), (9, 10),
                 (0, 6), (1, 6), (0, 8), (1, 10), (11, 0), (15, 1), (12, 8), (14, 10), (8, 13), (10, 13)]
        for a, b in lines:
            out += (f'<line class="ml" x1="{pts[a][0]:.1f}" y1="{pts[a][1]:.1f}" x2="{pts[b][0]:.1f}" y2="{pts[b][1]:.1f}" '
                    f'stroke="#7DE3FF" stroke-opacity=".55" stroke-width="1"/>')
        for i, (x, y) in enumerate(pts):
            out += (f'<circle class="lm" style="animation-delay:{i * .06:.2f}s" cx="{x:.1f}" cy="{y:.1f}" r="2.3" fill="#E6FBFF" '
                    f'stroke="#22D3EE" stroke-width="1"/>')
        tag = f"face mesh · {len(pts)} landmarks"
        tw = len(tag) * 6.7 + 14
        out += (f'<g class="azl"><rect x="{cx - tw / 2:.1f}" y="{y1 - 24:.1f}" width="{tw:.1f}" height="18" rx="4" fill="#0A0814" fill-opacity=".85" stroke="#22D3EE" stroke-opacity=".6"/>'
                f'<text x="{cx}" y="{y1 - 11:.1f}" text-anchor="middle" font-family="{M}" font-size="11" fill="#9BEAFF">{e(tag)}</text></g>')
        css += (f".lm{{opacity:0;transform-box:fill-box;transform-origin:center;animation:lm {D}s ease infinite}}"
                "@keyframes lm{0%,43%{opacity:0;transform:scale(0)}46%,100%{opacity:1;transform:scale(1)}}"
                f".ml{{stroke-dasharray:60;stroke-dashoffset:60;animation:ml {D}s ease infinite}}"
                "@keyframes ml{0%,48%{stroke-dashoffset:60}56%,100%{stroke-dashoffset:0}}"
                f".azl{{opacity:0;animation:azl {D}s ease infinite}}@keyframes azl{{0%,55%{{opacity:0}}58%,100%{{opacity:1}}}}")
    if variant == "readout":
        rows = [("class", "data_scientist", INK), ("skills", "python · ml · web", INK), ("status", "open_to_roles ✓", MINT)]
        px, py, pw, ph = cx - 82, cy + 30, 164, 58
        out += f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="8" fill="#0A0814" fill-opacity=".86" stroke="{VIO}" stroke-opacity=".5"/>'
        for i, (kk, vv, c) in enumerate(rows):
            y = py + 17 + i * 16
            out += (f'<g class="ro ro{i}"><text x="{px + 10}" y="{y}" font-family="{M}" font-size="10.5" fill="{DIM}">{kk}</text>'
                    f'<text x="{px + 56}" y="{y}" font-family="{M}" font-size="10.5" font-weight="700" fill="{c}">{e(vv)}</text></g>')
        for i in range(3):
            a = 60 + i * 4
            css += f".ro{i}{{opacity:0;animation:ro{i} {D}s ease infinite}}@keyframes ro{i}{{0%,{a}%{{opacity:0}}{a + 2}%,100%{{opacity:1}}}}"
    defs = (f'<defs><linearGradient id="scanfade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{PINK}" stop-opacity="0"/>'
            f'<stop offset="1" stop-color="{PINK}" stop-opacity=".35"/></linearGradient></defs>')
    return defs + f'<g class="az">{out}</g>', css


def header(variant="pulse", fname="header.svg", logos_only=True, chip="a", wing=None, H=540, wscale=(1, 1)):
    W = 1000                      # H: tall enough for the wolf's ears and muzzle, with room to spare
    cx, cy, R = 262, H // 2, 110
    DY = (H - 470) // 2           # the text column was laid out for 470; centre it in the taller card
    D = 15.0

    im = Image.open(AVATAR).convert("RGB")
    if im.size == (460, 460):   # the small GitHub avatar: cut a face-centred square out of it
        im = im.crop((92, 10, 368, 286))
    # otherwise the photo is already a face-centred square (src-img/avatar-hd.jpg, cut from the full-size original)
    # shown about 220 px wide, so 440 px keeps it sharp on high-density screens
    big = im.resize((440, 440), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=.8, percent=35, threshold=2))
    buf = io.BytesIO()
    big.save(buf, "JPEG", quality=93, optimize=True, subsampling=0)
    im = im.resize((300, 300), Image.LANCZOS)   # the dot colours still sample from this
    src = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()

    # 1) scatter plot -> portrait: photo-coloured points start as a scatter plot, then fit into the face
    N = 20
    cell = 2 * R / N
    small = im.resize((N, N), Image.BOX)
    rnd = random.Random(7)
    pts = ""
    for j in range(N):
        for i in range(N):
            px, py = cx - R + (i + .5) * cell, cy - R + (j + .5) * cell
            if math.hypot(px - cx, py - cy) > R - cell * .4:
                continue
            r, g, b = small.getpixel((i, j))
            # scatter target: a noisy upward trend across the plot area, like real data
            u = rnd.random()
            sx = cx - 140 + u * 280
            sy = cy + 110 - u * 200 + rnd.gauss(0, 34)
            d = math.hypot(px - cx, py - cy) / R
            pts += (f'<circle class="pt" cx="{px:.1f}" cy="{py:.1f}" r="{cell * .46:.1f}" fill="#{r:02X}{g:02X}{b:02X}" '
                    f'style="--dx:{sx - px:.0f}px;--dy:{sy - py:.0f}px;animation-delay:{d * .5 + rnd.uniform(0, .2):.2f}s"/>')
    axes = (f'<g class="axes"><path d="M{cx - 160} {cy - 130}V{cy + 140}H{cx + 165}" fill="none" stroke="#ffffff" stroke-opacity=".22" stroke-width="1.5"/>'
            f'<path class="fit" d="M{cx - 150} {cy + 112}L{cx + 150} {cy - 88}" stroke="{PINK}" stroke-width="2.5" stroke-linecap="round"/>'
            f'<text x="{cx - 150}" y="{cy - 136}" font-family="{M}" font-size="12" fill="{DIM}">model.fit(me)</text></g>')

    # 2) polar activity wave around the photo: 52 weeks, busier weeks push the curve out
    wk = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks][-52:]
    mx = max(wk) or 1
    base, amp = R + 16, 42
    P = []
    for k, v in enumerate(wk):
        a = math.radians(-90 + k * 360 / len(wk))
        rr = base + amp * (v / mx) ** .7
        P.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    n = len(P)
    path = f"M{P[0][0]:.1f},{P[0][1]:.1f}"
    for k in range(n):  # closed Catmull-Rom -> cubic Bezier
        p0, p1, p2, p3 = P[k - 1], P[k], P[(k + 1) % n], P[(k + 2) % n]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        path += f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
    path += "Z"
    wave = (f'<path d="{path}" fill="url(#wavefill)" fill-rule="evenodd" class="wavefill"/>'
            f'<path d="{path}" fill="none" stroke="url(#wave)" stroke-width="2.4" stroke-linejoin="round" class="wave"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{base}" fill="none" stroke="#ffffff" stroke-opacity=".07"/>')

    # 3) orbit of tools; each pill counter-rotates so its text stays upright
    tools = [("Python", BLUE), ("TensorFlow", "#FF9F43"), ("React", "#22D3EE"), ("FastAPI", MINT),
             ("PostgreSQL", "#60A5FA"), ("Supabase", MINT), ("scikit-learn", "#FFB547"), ("Vercel", INK), ("Gemini", "#8E75FF")]
    RO = R + 82
    orb = f'<circle cx="{cx}" cy="{cy}" r="{RO}" fill="none" stroke="#ffffff" stroke-opacity=".08" stroke-dasharray="2 8"/>'
    for k, (name, col) in enumerate(tools):
        a = math.radians(-90 + k * 360 / len(tools) + 20)
        x, y = cx + RO * math.cos(a), cy + RO * math.sin(a)
        w = len(name) * 7.0 + 38
        col = brand(SLUG[name])
        if logos_only:   # round badge with just the logo, a little bigger
            if name == "PostgreSQL":   # its brand blue is too dark on this background
                col = "#7FB2FF"
            orb += (f'<g class="pill"><animateTransform attributeName="transform" type="rotate" from="0 {x:.1f} {y:.1f}" to="-360 {x:.1f} {y:.1f}" dur="90s" repeatCount="indefinite"/>'
                    f'<circle cx="{x:.1f}" cy="{y:.1f}" r="19" fill="#120E24" stroke="{col}" stroke-opacity=".55"/>'
                    f'<circle cx="{x:.1f}" cy="{y:.1f}" r="19" fill="{col}" fill-opacity=".08"/>'
                    + icon(SLUG[name], x - 10, y - 10, 20, col) + '</g>')
            continue
        orb += (f'<g class="pill"><animateTransform attributeName="transform" type="rotate" from="0 {x:.1f} {y:.1f}" to="-360 {x:.1f} {y:.1f}" dur="90s" repeatCount="indefinite"/>'
                f'<rect x="{x - w / 2:.1f}" y="{y - 14:.1f}" width="{w:.1f}" height="28" rx="14" fill="#120E24" stroke="{col}" stroke-opacity=".5"/>'
                + icon(SLUG[name], x - w / 2 + 9, y - 7, 14)
                + f'<text x="{x - w / 2 + 29:.1f}" y="{y + 4.5:.1f}" font-family="{F}" font-size="12" fill="{INK}">{e(name)}</text></g>')
    orbit = (f'<g class="orbit"><animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="90s" repeatCount="indefinite"/>{orb}</g>')

    az_svg, az_css = analyzer(variant, cx, cy, R, D)
    wing_svg, wing_css, wing_front = "", "", ""
    if wing:   # wings replace the activity ring
        from wings import wings as draw_wings
        wing_svg, wing_css, wing_front = draw_wings(wing, cx, cy, R, wk, **({"scale": wscale} if wing.startswith("wolfline") else {}))
        wave = ""
        if wing == "wolfgeo2":   # the logos would keep sliding over the wolf's eyes and nose
            orbit = ""
    photo = (f'<clipPath id="pc"><circle cx="{cx}" cy="{cy}" r="{R}"/></clipPath>'
             f'<circle cx="{cx}" cy="{cy}" r="{R + 150}" fill="url(#halo)"/>'
             f'{wing_svg}{orbit}{wave}'
             f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="#120E24"/>'
             f'<g class="photo"><image href="{src}" xlink:href="{src}" x="{cx - R}" y="{cy - R}" width="{2 * R}" height="{2 * R}" clip-path="url(#pc)" preserveAspectRatio="xMidYMid slice"/></g>'
             f'{axes}{pts}{az_svg}'
             f'<circle cx="{cx}" cy="{cy}" r="{R + 5}" fill="none" stroke="url(#ring)" stroke-width="3" class="ring" '
             f'stroke-dasharray="{2 * math.pi * (R + 5) * .7:.0f} {2 * math.pi * (R + 5) * .3:.0f}" stroke-linecap="round"/>{wing_front}')

    # right column
    x0 = 534
    right = (f'<text x="{x0}" y="92" font-family="{M}" font-size="15" class="rise"><tspan fill="{MUTE}">~/amarsai </tspan><tspan fill="{MINT}">$</tspan><tspan fill="{INK}"> whoami</tspan></text>'
             f'<g class="rise" style="animation-delay:.15s"><path transform="translate({x0 - 2} 160)" d="{NAME['Amareshwar']['d']}" fill="url(#name)"/></g>'
             f'<g class="rise" style="animation-delay:.25s"><path transform="translate({x0 - 2} 224)" d="{NAME['Thuraka']['d']}" fill="url(#name)"/></g>'
             f'<text x="{x0}" y="268" font-family="{M}" font-size="16" fill="{PINK}" class="rise" style="animation-delay:.35s">›</text>')
    lines = ["B.E. Data Science, Class of ’27", "Building ML-powered web apps", "React + FastAPI, frontend to database",
             "Turning data into products people use", "From notebook to production", "Training models on GPUs",
             "Shipping live apps on Vercel & Cloudflare", "Open to internships and full-time roles"]
    slot = 3.6  # seconds per line: type, then hold to read
    TD = slot * len(lines)
    for k, ln in enumerate(lines):
        a = k * slot + .2
        right += typed(ln, x0 + 22, 268, 16, "#FFD9F6", a, a + slot - .25, TD, .045, f"tg tg{k}")
    def pin(x, y, c):  # location pin, drawn in a 18x18 box whose top-left is (x, y)
        return (f'<path d="M{x + 9} {y + 17}s-6-6.2-6-10.5a6 6 0 0 1 12 0c0 4.3-6 10.5-6 10.5z" fill="none" stroke="{c}" stroke-width="1.8" stroke-linejoin="round"/>'
                f'<circle cx="{x + 9}" cy="{y + 6.5}" r="2.2" fill="{c}"/>')

    def cap(x, y, c):  # graduation cap
        return (f'<path d="M{x} {y + 7}l9-4.5 9 4.5-9 4.5z" fill="none" stroke="{c}" stroke-width="1.8" stroke-linejoin="round"/>'
                f'<path d="M{x + 4} {y + 9.2}v4c2.8 2 7.2 2 10 0v-4M{x + 17} {y + 7}v5" fill="none" stroke="{c}" stroke-width="1.8" stroke-linecap="round"/>')

    def bolt(x, y, c):  # lightning bolt
        return f'<path d="M{x + 10.5} {y + 1}l-7 9.5h5l-1.5 7.5 7-9.8h-5z" fill="{c}"/>'

    chips = [(pin, "#FF8A4C", "Bengaluru, Karnataka"), (cap, "#FFD166", "MVJ College of Engineering"),
             (bolt, MINT, "Exploring: LLM agents · GPU-accelerated ML · MLOps")]
    for k, (draw, c, t) in enumerate(chips):
        y = 312 + k * 27
        right += (f'<g class="rise" style="animation-delay:{.45 + k * .1:.2f}s">{draw(x0, y - 16, c)}'
                  f'<text x="{x0 + 28}" y="{y - 2}" font-family="{F}" font-size="15.5" fill="{MUTE}">{e(t)}</text></g>')
    right += f'<rect x="{x0}" y="378" width="{W - 48 - x0}" height="1" fill="#ffffff" fill-opacity=".08"/>'
    if chip == "a":   # pill in the top-right corner: neutral glass pill, green dot that breathes, green light on the edge
        t = "Let’s collab"
        cw, ch, top = 150, 36, 27
        dx, dy = W - 48 - cw + 22, top + ch / 2
        px = W - 48 - cw
        ring = lambda delay: (f'<circle class="chipwave" cx="{dx}" cy="{dy}" r="5.5" fill="none" stroke="#6EE7B7" stroke-width="2" opacity="0">'
                              f'<animate attributeName="r" values="5.5;15" dur="2.4s" begin="{delay}s" repeatCount="indefinite"/>'
                              f'<animate attributeName="opacity" values=".95;0" dur="2.4s" begin="{delay}s" repeatCount="indefinite"/></circle>')
        right += (f'<defs><filter id="chipglow" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="3"/></filter>'
                  f'<linearGradient id="chipedge" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{MINT}" stop-opacity=".75"/>'
                  f'<stop offset=".55" stop-color="#ffffff" stop-opacity=".14"/><stop offset="1" stop-color="#ffffff" stop-opacity=".1"/></linearGradient></defs>'
                  f'<g class="rise" style="animation-delay:.5s">'
                  f'<rect x="{px}" y="{top}" width="{cw}" height="{ch}" rx="{ch / 2}" fill="#ffffff" fill-opacity=".045" stroke="url(#chipedge)" stroke-width="1.2"/>'
                  # a short green light that runs slowly around the edge
                  f'<rect class="chiprun" x="{px}" y="{top}" width="{cw}" height="{ch}" rx="{ch / 2}" fill="none" stroke="{MINT}" stroke-width="1.6" '
                  f'stroke-linecap="round" pathLength="100" stroke-dasharray="12 88" opacity=".9">'
                  f'<animate attributeName="stroke-dashoffset" values="100;0" dur="6s" repeatCount="indefinite"/></rect>'
                  f'<circle class="chipdot" cx="{dx}" cy="{dy}" r="11" fill="{MINT}" opacity=".25" filter="url(#chipglow)"/>'
                  + ring(0) + ring(1.2) +
                  f'<circle cx="{dx}" cy="{dy}" r="5.5" fill="#34D399"/>'
                  f'<text x="{dx + 17}" y="{dy + 5.5:.1f}" font-family="{F}" font-size="15.5" font-weight="600" fill="#EDE9FE">{t}</text></g>')
    elif chip == "b":   # terminal-style status on the whoami line
        t = "open to internships & jobs"
        cw = len(t) * 7.05 + 40
        right += (f'<g class="rise" style="animation-delay:.5s"><rect x="{W - 48 - cw:.1f}" y="73" width="{cw:.1f}" height="26" rx="6" fill="#0A0814" stroke="{MINT}" stroke-opacity=".45"/>'
                  f'<circle class="chipwave" cx="{W - 48 - cw + 16:.1f}" cy="86" r="4" fill="none" stroke="{MINT}" stroke-width="1.4">'
                  f'<animate attributeName="r" values="4;11" dur="2.2s" repeatCount="indefinite"/>'
                  f'<animate attributeName="opacity" values=".85;0" dur="2.2s" repeatCount="indefinite"/></circle>'
                  f'<circle class="chipdot" cx="{W - 48 - cw + 16:.1f}" cy="86" r="4" fill="{MINT}"/>'
                  f'<text x="{W - 48 - cw + 28:.1f}" y="90.5" font-family="{M}" font-size="11.5" fill="#B7F5D8">{e(t)}</text></g>')
    stats = [(str(TOTAL), "contributions"), ("5", "live projects"), ("6", "certifications"), (str(REPOS), "public repos")]
    x = x0
    for k, (v, lab) in enumerate(stats):
        right += (f'<g class="rise" style="animation-delay:{.6 + k * .08:.2f}s"><text x="{x}" y="422" font-family="{F}" font-size="32" font-weight="600" fill="{INK}">{v}</text>'
                  f'<text x="{x}" y="444" font-family="{M}" font-size="11.5" fill="{DIM}">{lab}</text></g>')
        x += max(len(v) * 19, len(lab) * 7) + 24

    defs = (f'<defs><radialGradient id="halo"><stop offset="0" stop-color="{VIO}" stop-opacity=".30"/><stop offset=".6" stop-color="{PINK}" stop-opacity=".06"/><stop offset="1" stop-color="{PINK}" stop-opacity="0"/></radialGradient>'
            f'<linearGradient id="ring" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{BLUE}"/><stop offset=".5" stop-color="{VIO}"/><stop offset="1" stop-color="{PINK}"/></linearGradient>'
            f'<linearGradient id="wave" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{BLUE}"/><stop offset=".55" stop-color="{VIO}"/><stop offset="1" stop-color="{PINK}"/></linearGradient>'
            f'<radialGradient id="wavefill" cx="{cx}" cy="{cy}" r="{base + amp}" gradientUnits="userSpaceOnUse"><stop offset="{(R / (base + amp)):.2f}" stop-color="{VIO}" stop-opacity="0"/><stop offset="1" stop-color="{PINK}" stop-opacity=".35"/></radialGradient>'
            f'<linearGradient id="name" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="420" y2="0"><stop offset="0" stop-color="#FFFFFF"/><stop offset="1" stop-color="#E3C4FF"/></linearGradient></defs>')

    L = 2 * math.pi * (base + amp)
    css = (".rise{opacity:0;animation:rise .8s cubic-bezier(.16,1,.3,1) forwards}@keyframes rise{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}"
           ".cur{animation:blink 1s steps(1) infinite}@keyframes blink{50%{opacity:0}}"
           f".wave{{stroke-dasharray:{L:.0f};stroke-dashoffset:{L:.0f};animation:draw 3s ease-out .4s forwards}}@keyframes draw{{to{{stroke-dashoffset:0}}}}"
           ".wavefill{opacity:0;animation:fadein 1.5s ease 2.2s forwards}@keyframes fadein{to{opacity:1}}"
           f".ring{{transform-box:view-box;transform-origin:{cx}px {cy}px;animation:spin 10s linear infinite}}@keyframes spin{{to{{transform:rotate(360deg)}}}}"
           # timeline (D s): scatter plot 0-18%, fit into face 18-32%, photo 34-84%, break back to scatter 86-100%
           f".pt{{opacity:0;transform-box:fill-box;transform-origin:center;animation:pt {D}s cubic-bezier(.45,0,.2,1) infinite}}"
           "@keyframes pt{0%{opacity:0;transform:translate(var(--dx),var(--dy)) scale(.45)}"
           "4%,18%{opacity:1;transform:translate(var(--dx),var(--dy)) scale(.45)}"
           "32%{opacity:1;transform:none}36%,84%{opacity:0;transform:none}"
           "87%{opacity:1;transform:none}100%{opacity:0;transform:translate(var(--dx),var(--dy)) scale(.45)}}"
           f".photo{{animation:photo {D}s ease infinite}}@keyframes photo{{0%,30%{{opacity:0}}37%,84%{{opacity:1}}89%,100%{{opacity:0}}}}"
           f".axes{{animation:axes {D}s ease infinite}}@keyframes axes{{0%{{opacity:0}}5%,20%{{opacity:1}}28%,100%{{opacity:0}}}}"
           f".fit{{stroke-dasharray:380;animation:fit {D}s ease infinite}}@keyframes fit{{0%,7%{{stroke-dashoffset:380}}16%,100%{{stroke-dashoffset:0}}}}"
           + REDUCED + ".rise,.wave,.wavefill{animation:none;opacity:1;stroke-dashoffset:0}.pt,.axes{display:none}.photo{animation:none;opacity:1}"
           ".ring{animation:none}.chipwave,.chiprun{display:none}.chipdot{animation:none}.orbit,.pill{transform:none!important}.tg tspan{font-size:0!important}.tg0 tspan{font-size:16px!important}.tg0 .cur{font-size:0!important}}")
    label = (f"Amareshwar Thuraka. Data science student building ML-powered, full-stack web apps. Open to roles. "
             f"{TOTAL} contributions in the last year, 5 live projects, 6 certifications.")
    m_svg, m_css = mascot("h", 919, 202 + DY, 32,
                          "0%,12%{transform:none}18%,34%{transform:translate(-7px,0)}40%,54%{transform:translate(-6px,6px)}60%,82%{transform:translate(0,-1px)}88%,100%{transform:none}",
                          9, "0%,70%,76%,100%{transform:scaleY(1)}73%{transform:scaleY(.1)}",
                          ".pkh{opacity:0;transform-box:fill-box;transform-origin:50% 100%;animation:pkh .9s cubic-bezier(.34,1.56,.64,1) 1.1s forwards}"
                          "@keyframes pkh{from{opacity:0;transform:translateY(14px) scale(.6)}to{opacity:1;transform:none}}")
    right = f'<g transform="translate(0 {DY})">{right}</g>'
    save(fname, frame(W, H, defs + photo + right + m_svg, css + m_css + az_css + wing_css, label))


# ───────────────────────── TRAINING RUN ─────────────────────────
def training():
    W, H = 1000, 350
    D, colstep = 16.0, .16  # slower sweep: about 8.5 s across the year, then about 5.5 s to read it
    x0, y0, cs, gap = 64, 86, 12.5, 3.6
    st = cs + gap
    peak = max(d["contributionCount"] for d in days) or 1
    nz = sorted(d["contributionCount"] for d in days if d["contributionCount"])
    q = [nz[min(len(nz) - 1, int(len(nz) * p))] for p in (.25, .5, .75)] if nz else [1, 2, 3]
    lvl = lambda c: 0 if c == 0 else 1 + sum(c > t for t in q)
    busiest = max(days, key=lambda d: d["contributionCount"])
    cells, months, last_m, bxy = "", "", None, None
    ncol = len(weeks)
    colcss = ""
    for wi, w in enumerate(weeks):
        # each week's column builds up out of nothing as the beam and the line reach it
        a_ = 100 * wi * colstep / D
        colcss += (f".k{wi}{{animation:k{wi} {D}s infinite}}@keyframes k{wi}{{0%,{a_:.2f}%{{opacity:0;transform:scaleY(.15)}}"
                   f"{a_ + 2.2:.2f}%{{opacity:1;transform:scaleY(1.08)}}{a_ + 3.6:.2f}%,88%{{opacity:1;transform:none}}96%,100%{{opacity:0;transform:scaleY(.15)}}}}")
        cells += f'<g class="col k{wi}">'
        for d in w["contributionDays"]:
            date = dt.date.fromisoformat(d["date"])
            di = (date.weekday() + 1) % 7
            x, y = x0 + wi * st, y0 + di * st
            lv = lvl(d["contributionCount"])
            tip = f'<title>{date.strftime("%d %b %Y")}: {d["contributionCount"]} contributions</title>'
            if lv:
                cells += (f'<rect class="c" x="{x:.1f}" y="{y:.1f}" width="{cs}" height="{cs}" rx="3.2" fill="{RAMP[0]}" '
                          f'style="--c:{RAMP[lv]};animation-delay:{wi * colstep:.2f}s">{tip}</rect>')
            else:
                cells += f'<rect x="{x:.1f}" y="{y:.1f}" width="{cs}" height="{cs}" rx="3.2" fill="{RAMP[0]}">{tip}</rect>'
            if d is busiest:
                bxy = (x + cs / 2, y + cs / 2, wi)
            if date.day <= 7 and di == 0 and date.month != last_m:
                months += f'<text x="{x:.1f}" y="{y0 - 10}" font-family="{M}" font-size="11" fill="{DIM}">{date.strftime("%b")}</text>'
                last_m = date.month
        cells += '</g>'
    gx1 = x0 + ncol * st
    sweep = ncol * colstep
    pct = 100 * sweep / D
    # weekly activity curve under the grid, drawn in step with the beam
    wk = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks]
    mx = max(wk) or 1
    yb, yt = 286, 240
    P = [(x0 + (i + .5) * st, yb - (yb - yt) * v / mx) for i, v in enumerate(wk)]
    path = f"M{P[0][0]:.1f},{P[0][1]:.1f}"
    for (ax, ay), (bx, by) in zip(P, P[1:]):
        mxp = (ax + bx) / 2
        path += f" C{mxp:.1f},{ay:.1f} {mxp:.1f},{by:.1f} {bx:.1f},{by:.1f}"
    area = path + f" L{P[-1][0]:.1f},{yb} L{P[0][0]:.1f},{yb} Z"
    bx_, by_, bw = bxy
    bdate = dt.date.fromisoformat(busiest["date"]).strftime("%b %d")
    bdelay = bw * colstep
    callw = 196
    cx_ = min(max(bx_ - callw / 2, x0), gx1 - callw)
    body = (
        f'<defs><linearGradient id="beam" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{PINK}" stop-opacity="0"/><stop offset=".7" stop-color="{PINK}" stop-opacity=".35"/><stop offset="1" stop-color="#ffffff" stop-opacity=".9"/></linearGradient>'
        f'<linearGradient id="ln" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{BLUE}"/><stop offset=".5" stop-color="{VIO}"/><stop offset="1" stop-color="{PINK}"/></linearGradient>'
        f'<linearGradient id="ar" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#B45CF0" stop-opacity=".35"/><stop offset="1" stop-color="#B45CF0" stop-opacity="0"/></linearGradient>'
        f'<clipPath id="sweepclip"><rect class="reveal" x="{x0 - 4}" y="234" width="{gx1 - x0 + 8:.0f}" height="60"/></clipPath></defs>'
        f'<text x="40" y="46" font-family="{M}" font-size="13" letter-spacing="2" fill="#C4A8FF">TRAINING RUN</text>'
        f'<text x="168" y="46" font-family="{M}" font-size="13" fill="{DIM}">· each column is one week of my work</text>'
        f'<text x="{W - 40}" y="48" text-anchor="end" font-family="{F}" font-size="26" font-weight="600" fill="{INK}">{TOTAL}<tspan font-size="14" font-weight="400" fill="{MUTE}"> contributions in the last 12 months</tspan></text>'
        + months + cells
        + f'<circle class="hit" cx="{bx_:.1f}" cy="{by_:.1f}" r="11" fill="none" stroke="#ffffff" stroke-width="1.6"/>'
        + f'<g class="call"><rect x="{cx_:.1f}" y="{y0 + 7 * st + 4:.1f}" width="{callw}" height="24" rx="12" fill="#F2EEFF"/>'
          f'<text x="{cx_ + callw / 2:.1f}" y="{y0 + 7 * st + 20:.1f}" text-anchor="middle" font-family="{M}" font-size="11.5" fill="#1A1033">best day: {busiest["contributionCount"]} on {bdate}</text></g>'
        + f'<g clip-path="url(#sweepclip)"><path d="{area}" fill="url(#ar)"/><path d="{path}" fill="none" stroke="url(#ln)" stroke-width="2.5" stroke-linecap="round"/></g>'
        + f'<line x1="{x0}" y1="{yb}" x2="{gx1:.0f}" y2="{yb}" stroke="#ffffff" stroke-opacity=".07"/>'
        + f'<rect class="beam" x="{x0 - 46}" y="{y0 - 6}" width="46" height="{yb - y0 + 10}" fill="url(#beam)"/>'
        # progress bar
        + f'<rect x="{x0}" y="306" width="{gx1 - x0:.0f}" height="5" rx="2.5" fill="#ffffff" fill-opacity=".07"/>'
          f'<rect class="prog" x="{x0}" y="306" width="{gx1 - x0:.0f}" height="5" rx="2.5" fill="url(#ln)"/>'
          f'<text x="{x0}" y="332" font-family="{M}" font-size="11.5" fill="{DIM}">week {ncol} of {ncol}</text>'
          f'<text class="done" x="{gx1:.0f}" y="332" text-anchor="end" font-family="{M}" font-size="11.5" fill="{MINT}">✓ full year shown · updated daily</text>'
    )
    L = 2400
    css = (".col{transform-box:fill-box;transform-origin:50% 100%}" + colcss +
           f".c{{animation:lit {D}s ease infinite both}}"
           "@keyframes lit{0%{fill:#1A1530}1.5%{fill:#FFE3FA}5%,88%{fill:var(--c)}97%,100%{fill:#1A1530}}"
           f".beam{{opacity:0;animation:beam {D}s linear infinite}}"
           f"@keyframes beam{{0%{{opacity:0;transform:translateX(0)}}1%{{opacity:1}}{pct:.1f}%{{opacity:1;transform:translateX({gx1 - x0 + 46:.0f}px)}}{pct + 2:.1f}%,100%{{opacity:0;transform:translateX({gx1 - x0 + 46:.0f}px)}}}}"
           f".reveal{{transform-box:fill-box;transform-origin:left;animation:rv {D}s linear infinite}}"
           f"@keyframes rv{{0%{{transform:scaleX(0)}}{pct:.1f}%,88%{{transform:scaleX(1)}}97%,100%{{transform:scaleX(0)}}}}"
           f".prog{{transform-box:fill-box;transform-origin:left;animation:rv {D}s linear infinite}}"
           f".done{{opacity:0;animation:done {D}s ease infinite}}@keyframes done{{0%,{pct:.1f}%{{opacity:0}}{pct + 4:.1f}%,86%{{opacity:1}}92%,100%{{opacity:0}}}}"
           # peak marker shares the run's clock: it appears when the beam reaches the peak, leaves with the rest
           f".hit,.call{{opacity:0;animation:hit {D}s ease infinite}}"
           f"@keyframes hit{{0%,{100 * bdelay / D + 1:.1f}%{{opacity:0}}{100 * bdelay / D + 5:.1f}%,88%{{opacity:1}}96%,100%{{opacity:0}}}}"
           + REDUCED + ".col{animation:none!important;opacity:1;transform:none}.c{animation:none;fill:var(--c)}.beam{display:none}.reveal,.prog{animation:none}.done,.hit,.call{animation:none;opacity:1}}")
    label = f"Contribution graph: {TOTAL} contributions in the last year, peak {busiest['contributionCount']} on {bdate}"
    mx_, my_ = gx1 + 40, y0 + 3 * st + cs / 2
    p = pct
    m_svg, m_css = mascot("t", mx_, my_, 24,
                          f"0%{{transform:translate(-6px,0);animation-timing-function:linear}}{p:.1f}%{{transform:translate(-1px,0)}}"
                          f"{p + 6:.1f}%,{p + 30:.1f}%{{transform:translate(-3px,-4px)}}{p + 36:.1f}%,86%{{transform:none}}96%,100%{{transform:translate(-6px,0)}}",
                          D, f"0%,{p + 1:.1f}%,{p + 5:.1f}%,100%{{transform:scaleY(1)}}{p + 3:.1f}%{{transform:scaleY(.1)}}")
    save("training.svg", frame(W, H, body + m_svg, css + m_css, label))


# ───────────────────────── PROJECT CARDS ─────────────────────────
PROJECTS = [
    ("houseprice-insight", "Price prediction", ["Bengaluru house prices with an honest range,", "feature influence and similar homes."],
     "0.69", "R² on new homes", ["Python", "scikit-learn", "FastAPI", "React", "PostgreSQL"], "Python", "#3572A5", True, ("#7C5CFF", "#3B82F6")),
    ("vehicle-damage-detection", "Computer vision", ["Spots the type of car damage from one photo.", "Two deep-learning models, compared head to head."],
     "72.7%", "accuracy on new photos", ["TensorFlow", "Keras", "FastAPI", "React"], "TypeScript", "#3178C6", True, ("#FF4FD8", "#FF7A59")),
    ("campusnex", "Product · College ERP", ["Attendance, internal marks, exam seating, results", "for Indian colleges, with low-attendance alerts."],
     "Live", "campusnex.amarsai.in", ["React", "Tailwind", "Supabase", "PostgreSQL"], "JavaScript", "#F1E05A", False, ("#14B8A6", "#34D399")),
    ("civicintent", "Civic tech", ["Say what you need, and it fills the forms for you.", "Powered by Gemini, in 4 languages."],
     "Live", "on Vercel", ["TypeScript", "Gemini", "Supabase", "Vercel"], "TypeScript", "#3178C6", True, ("#F59E0B", "#FDE047")),
    ("nvidia-gpu-ml-jax-labs", "GPU · Labs", ["GPU-accelerated ML and data analytics labs", "from the Google Cloud × NVIDIA pathways."],
     "14.5×", "faster on GPU", ["JAX", "RAPIDS", "cuML", "XGBoost"], "Jupyter Notebook", "#DA5B0B", True, ("#9BE15D", "#22C55E")),
    ("tokentrim", "LLM cost check", ["Finds a cheaper AI setup for your LLM API bill", "that still does the job well."],
     "36", "models compared", ["Next.js", "TypeScript", "Gemini", "PostgreSQL"], "TypeScript", "#3178C6", False, ("#4F7DFF", "#22D3EE")),
]


def projects():
    W, H = 600, 320
    for idx, (name, tag, desc, metric, mlabel, chips, lang, lcol, public, (c1, c2)) in enumerate(PROJECTS, 1):
        live = name != "nvidia-gpu-ml-jax-labs"
        badge = (f'<g><rect x="{W - 156}" y="30" width="68" height="26" rx="13" fill="{MINT}" fill-opacity=".14" stroke="{MINT}" stroke-opacity=".5"/>'
                 f'<circle cx="{W - 140}" cy="43" r="4" fill="{MINT}"/><circle class="ping" cx="{W - 140}" cy="43" r="4" fill="none" stroke="{MINT}" stroke-width="2"/>'
                 f'<text x="{W - 130}" y="48" font-family="{F}" font-size="13" fill="#9EF0C8">Live</text></g>') if live else ""
        vis = "Public" if public else "Private"
        vw = len(vis) * 7 + 22
        chipsvg, x = "", 32
        for k, c in enumerate(chips):
            has = c in SLUG
            w = len(c) * 7.6 + (44 if has else 26)
            tx = x + (34 if has else 13)
            chipsvg += (f'<g class="pop" style="animation-delay:{.35 + k * .09:.2f}s"><rect x="{x:.0f}" y="262" width="{w:.0f}" height="28" rx="8" fill="#ffffff" fill-opacity=".06" stroke="{c1}" stroke-opacity=".35"/>'
                        + (icon(SLUG[c], x + 11, 269, 14) if has else "")
                        + f'<text x="{tx:.0f}" y="281" font-family="{F}" font-size="13.5" fill="#E4DEF7">{e(c)}</text></g>')
            x += w + 8
        lw = len(lang) * 7.6 + 34
        body = (
            f'<defs><linearGradient id="m{idx}" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#FFFFFF"/><stop offset="1" stop-color="{c2}"/></linearGradient>'
            f'<radialGradient id="w{idx}" cx="1" cy="0" r="1"><stop offset="0" stop-color="{c1}" stop-opacity=".85"/><stop offset=".5" stop-color="{c2}" stop-opacity=".22"/><stop offset="1" stop-color="{c2}" stop-opacity="0"/></radialGradient>'
            f'<linearGradient id="t{idx}" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient>'
            f'<linearGradient id="s{idx}" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".10"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
            f'<clipPath id="k{idx}"><rect width="{W}" height="{H}" rx="22"/></clipPath></defs>'
            f'<g clip-path="url(#k{idx})"><rect width="{W}" height="{H}" fill="url(#w{idx})"/><circle cx="-40" cy="{H + 40}" r="220" fill="{c2}" fill-opacity=".10"/>'
            f'<rect width="{W}" height="4" fill="url(#t{idx})"/>'
            f'<circle cx="{W + 10}" cy="-30" r="150" fill="none" stroke="{c1}" stroke-opacity=".18"/><circle cx="{W + 10}" cy="-30" r="200" fill="none" stroke="{c2}" stroke-opacity=".10"/>'
            f'<rect class="shine" x="-260" y="-40" width="200" height="{H + 80}" fill="url(#s{idx})" transform="skewX(-18)" style="animation-delay:{idx * 1.3:.1f}s"/></g>'
            f'<text x="32" y="48" font-family="{M}" font-size="12.5" fill="{c2}">{idx:02d} · {e(tag).upper()}</text>'
            + badge
            + f'<circle cx="{W - 46}" cy="43" r="17" fill="#ffffff" fill-opacity=".08" stroke="{c1}" stroke-opacity=".6"/>'
              f'<path class="nudge" d="M{W - 52} 49l12 -12M{W - 49} 37h9v9" fill="none" stroke="{INK}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'
            + f'<text x="32" y="94" font-family="{F}" font-size="29" font-weight="600" fill="#FFFFFF">{e(name)}</text>'
              f'<text x="32" y="127" font-family="{F}" font-size="16.5" fill="#A9A2C6">{e(desc[0])}</text>'
              f'<text x="32" y="150" font-family="{F}" font-size="16.5" fill="#A9A2C6">{e(desc[1])}</text>'
              f'<text x="30" y="226" font-family="{F}" font-size="60" font-weight="300" letter-spacing="-2" fill="url(#m{idx})" class="rise">{e(metric)}</text>'
              f'<text x="{38 + len(metric) * 33}" y="224" font-family="{F}" font-size="14.5" fill="{MUTE}" class="rise" style="animation-delay:.15s">{e(mlabel)}</text>'
            # language + visibility (top-right of the metric row)
            + f'<rect x="{W - 32 - lw - vw - 8:.0f}" y="200" width="{lw:.0f}" height="26" rx="13" fill="#000000" fill-opacity=".35"/>'
              f'<circle cx="{W - 32 - lw - vw - 8 + 15:.0f}" cy="213" r="5" fill="{lcol}"/>'
              f'<text x="{W - 32 - lw - vw - 8 + 26:.0f}" y="217.5" font-family="{M}" font-size="12" fill="{INK}">{e(lang)}</text>'
              f'<rect x="{W - 32 - vw:.0f}" y="200" width="{vw}" height="26" rx="13" fill="none" stroke="#ffffff" stroke-opacity=".25"/>'
              f'<text x="{W - 32 - vw / 2:.0f}" y="217.5" text-anchor="middle" font-family="{M}" font-size="11.5" fill="{MUTE}">{vis}</text>'
            + chipsvg)
        css = (".shine{animation:shine 7s ease-in-out infinite}@keyframes shine{0%,60%{transform:skewX(-18deg) translateX(0)}90%,100%{transform:skewX(-18deg) translateX(1000px)}}"
               ".nudge{animation:ng 2.6s ease-in-out infinite}@keyframes ng{0%,60%,100%{transform:none}30%{transform:translate(3px,-3px)}}"
               ".ping{transform-box:fill-box;transform-origin:center;animation:ping 2s ease-out infinite}@keyframes ping{from{transform:scale(1);opacity:.9}to{transform:scale(3.2);opacity:0}}"
               ".pop{opacity:0;transform-box:fill-box;transform-origin:center;animation:pop .6s cubic-bezier(.34,1.56,.64,1) forwards}@keyframes pop{from{opacity:0;transform:scale(.4)}to{opacity:1;transform:none}}"
               ".rise{opacity:0;animation:rise .8s cubic-bezier(.16,1,.3,1) forwards}@keyframes rise{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}"
               + REDUCED + ".shine{display:none}.nudge,.ping{animation:none}.pop,.rise{animation:none;opacity:1}}")
        save(f"project-{name}.svg", frame(W, H, body, css, f"{name}: {metric} {mlabel}. {' '.join(desc)}", glow=c1))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    header(wing="wolfline", H=660, wscale=(1.06, 1.36))   # main header: tall line-art wolf around the photo
    if os.environ.get("WINGS_DEMO"):
        for w in ("data", "phoenix", "butterfly", "dragon", "owl", "wolf", "wolfgeo", "wolfgeo2", "wolfline", "wolflineeyes"):
            header(fname=f"header-wings-{w}.svg", wing=w)
        for h, sx, sy in ((540, 1.0, 1.10), (580, 1.03, 1.18), (620, 1.05, 1.27), (660, 1.06, 1.36)):
            header(fname=f"header-wolf-h{h}.svg", wing="wolfline", H=h, wscale=(sx, sy))
    training()
    projects()
    footer()
