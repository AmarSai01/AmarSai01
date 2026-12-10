"""Wings that replace the activity ring around the header photo.

wings(style, cx, cy, R, wk) -> (svg, css)
style: "data" | "phoenix" | "butterfly" | "dragon" | "owl"
wk: weekly contribution counts (52 weeks); "data", "phoenix" and "owl" use them for feather lengths.
Everything is drawn in SVG and animated with CSS, so prefers-reduced-motion can stop it.
"""
import math

BLUE, VIO, PINK, CORAL, GOLD = "#4F7DFF", "#8B5CF6", "#FF4FD8", "#FF7A59", "#FFB547"


def _f(v):
    return f"{v:.1f}"


def _dir(s, a):
    """unit vector pointing outward (s=-1 left, +1 right), a degrees: negative = up"""
    r = math.radians(a)
    return s * math.cos(r), math.sin(r)


def _feather(x0, y0, dx, dy, L, w, curl=0.0):
    """pointed feather from (x0,y0) along (dx,dy); curl bends the middle upward"""
    nx, ny = -dy, dx
    mx, my = x0 + dx * L * .45, y0 + dy * L * .45 - curl * L
    tx, ty = x0 + dx * L, y0 + dy * L - curl * L * .6
    return (f"M{_f(x0)} {_f(y0)}Q{_f(mx + nx * w)} {_f(my + ny * w)} {_f(tx)} {_f(ty)}"
            f"Q{_f(mx - nx * w)} {_f(my - ny * w)} {_f(x0)} {_f(y0)}Z")


def _anim(side_roots, cls, flap, dur, open_from=.15):
    """open once (scale up from the root), then flap: rotate around each wing's root"""
    css = ""
    for s, (rx, ry) in side_roots.items():
        k = "L" if s < 0 else "R"
        a, b = flap
        css += (f".{cls}o{k}{{transform-box:view-box;transform-origin:{_f(rx)}px {_f(ry)}px;transform:scale({open_from});"
                f"animation:{cls}open 1.6s cubic-bezier(.16,1,.3,1) .3s forwards}}"
                f".{cls}f{k}{{transform-box:view-box;transform-origin:{_f(rx)}px {_f(ry)}px;"
                f"animation:{cls}flap{k} {dur}s ease-in-out 1.9s infinite}}"
                f"@keyframes {cls}flap{k}{{0%,100%{{transform:rotate({-s * -a}deg)}}50%{{transform:rotate({-s * b}deg)}}}}")
    css += (f"@keyframes {cls}open{{to{{transform:scale(1)}}}}"
            f"@media (prefers-reduced-motion: reduce){{[class*='{cls}o'],[class*='{cls}f']{{animation:none!important;transform:none!important}}}}")
    return css


def _wrap(s, cls, inner):
    k = "L" if s < 0 else "R"
    return f'<g class="{cls}o{k}"><g class="{cls}f{k}">{inner}</g></g>'


def _norm(wk):
    mx = max(wk) or 1
    return [(v / mx) ** .7 for v in wk]


# ---------------------------------------------------------------- 1. data wings
def data_wings(cx, cy, R, wk):
    vals = _norm(wk)
    halves = {-1: vals[:26], 1: vals[26:52]}
    defs, body, roots = "", "", {}
    for s, vs in halves.items():
        k = "L" if s < 0 else "R"
        rx, ry = cx + s * 30, cy - 12
        roots[s] = (rx, ry)
        defs += (f'<linearGradient id="dw{k}" gradientUnits="userSpaceOnUse" x1="{cx}" y1="0" x2="{cx + s * 250}" y2="0">'
                 f'<stop offset="0" stop-color="{VIO}"/><stop offset=".55" stop-color="{PINK}"/><stop offset="1" stop-color="{BLUE}"/></linearGradient>')
        n = len(vs)
        fe = ""
        for i in reversed(range(n)):          # lower feathers first, upper ones on top
            t = i / (n - 1)
            a = -80 + t * 132
            env = 92 + 66 * math.exp(-((t - .25) / .36) ** 2)
            L = env + vs[i] * 58
            w = 8 + L * .035
            dx, dy = _dir(s, a)
            fe += (f'<path d="{_feather(rx, ry, dx, dy, L, w)}" fill="url(#dw{k})" fill-opacity=".5" stroke="url(#dw{k})" stroke-opacity=".9" stroke-width=".8"/>'
                   f'<line x1="{_f(rx + dx * 40)}" y1="{_f(ry + dy * 40)}" x2="{_f(rx + dx * L * .93)}" y2="{_f(ry + dy * L * .93)}" stroke="#fff" stroke-opacity=".22" stroke-width=".7"/>')
        for i in range(14):                   # coverts: a softer inner layer
            t = i / 13
            a = -70 + t * 115
            dx, dy = _dir(s, a)
            fe += f'<path d="{_feather(rx, ry, dx, dy, 96 - 18 * t, 15)}" fill="{VIO}" fill-opacity=".28" stroke="#E9D5FF" stroke-opacity=".25" stroke-width=".6"/>'
        body += _wrap(s, "dw", fe)
    svg = f'<defs>{defs}<filter id="dwglow" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs><g filter="url(#dwglow)">{body}</g>'
    return svg, _anim(roots, "dw", (3, 6), 5)


# ---------------------------------------------------------------- 2. phoenix
def phoenix(cx, cy, R, wk):
    vals = _norm(wk)
    defs, body, roots = "", "", {}
    for s in (-1, 1):
        k = "L" if s < 0 else "R"
        vs = vals[:26] if s < 0 else vals[26:52]
        rx, ry = cx + s * 30, cy - 18
        roots[s] = (rx, ry)
        defs += (f'<linearGradient id="px{k}" gradientUnits="userSpaceOnUse" x1="{cx}" y1="0" x2="{cx + s * 250}" y2="0">'
                 f'<stop offset="0" stop-color="{PINK}"/><stop offset=".55" stop-color="{CORAL}"/><stop offset="1" stop-color="{GOLD}"/></linearGradient>')
        fe = ""
        for i in reversed(range(22)):
            t = i / 21
            a = -78 + t * 118
            L = 100 + 70 * math.exp(-((t - .2) / .34) ** 2) + vs[min(25, round(t * 25))] * 40
            dx, dy = _dir(s, a)
            fe += f'<path d="{_feather(rx, ry, dx, dy, L, 7 + L * .03, curl=.16)}" fill="url(#px{k})" fill-opacity=".55" stroke="{GOLD}" stroke-opacity=".45" stroke-width=".7"/>'
        body += _wrap(s, "px", fe)
    # flame tail under the photo
    tail = ""
    for j, (off, L, d) in enumerate([(-34, 84, 0), (-16, 112, .4), (0, 128, .8), (16, 108, .2), (34, 80, .6)]):
        x0, y0 = cx + off, cy + R - 14
        tail += (f'<path class="pxt" style="transform-origin:{_f(x0)}px {_f(y0)}px;animation-delay:-{d}s" '
                 f'd="M{_f(x0 - 9)} {_f(y0)}C{_f(x0 - 14)} {_f(y0 + L * .45)} {_f(x0 + 12)} {_f(y0 + L * .6)} {_f(x0 + off * .25)} {_f(y0 + L)}'
                 f'C{_f(x0 + 14)} {_f(y0 + L * .55)} {_f(x0 + 6)} {_f(y0 + L * .35)} {_f(x0 + 9)} {_f(y0)}Z" fill="url(#pxtail)"/>')
    defs += (f'<linearGradient id="pxtail" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{PINK}" stop-opacity=".85"/>'
             f'<stop offset=".6" stop-color="{CORAL}" stop-opacity=".6"/><stop offset="1" stop-color="{GOLD}" stop-opacity="0"/></linearGradient>')
    sparks = ""
    for j in range(12):
        x = cx + (j - 5.5) * 34 + (j % 3) * 7
        y = cy + 40 + (j * 37) % 90
        sparks += (f'<circle class="pxs" style="animation-delay:-{j * .45:.2f}s" cx="{_f(x)}" cy="{_f(y)}" r="{1.6 + (j % 3) * .6:.1f}" fill="{GOLD}"/>')
    css = (_anim(roots, "px", (3, 7), 4.4)
           + ".pxt{transform-box:view-box;animation:pxt 2.6s ease-in-out infinite}@keyframes pxt{0%,100%{transform:rotate(-4deg)}50%{transform:rotate(4deg)}}"
           ".pxs{opacity:0;animation:pxs 5.4s linear infinite}@keyframes pxs{0%{opacity:0;transform:translateY(0)}15%{opacity:.9}100%{opacity:0;transform:translateY(-120px)}}"
           "@media (prefers-reduced-motion: reduce){.pxt,.pxs{animation:none}.pxs{opacity:0}}")
    svg = (f'<defs>{defs}<filter id="pxglow" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="6" result="b"/>'
           f'<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>'
           f'<g filter="url(#pxglow)">{tail}{body}</g>{sparks}')
    return svg, css


# ---------------------------------------------------------------- 3. butterfly
def butterfly(cx, cy, R, wk):
    def side(s):
        X = lambda v: _f(cx + s * v)
        up = (f"M{X(8)} {_f(cy - 30)}C{X(60)} {_f(cy - 195)} {X(232)} {_f(cy - 205)} {X(218)} {_f(cy - 96)}"
              f"C{X(208)} {_f(cy - 38)} {X(92)} {_f(cy - 14)} {X(8)} {_f(cy - 6)}Z")
        lo = (f"M{X(8)} {_f(cy + 6)}C{X(122)} {_f(cy + 16)} {X(196)} {_f(cy + 84)} {X(156)} {_f(cy + 152)}"
              f"C{X(116)} {_f(cy + 198)} {X(42)} {_f(cy + 112)} {X(8)} {_f(cy + 32)}Z")
        veins = "".join(f'<path d="M{X(10)} {_f(cy - 14)}Q{X(ex * .5)} {_f(cy + (ey - cy) * .3)} {X(ex)} {_f(ey)}" fill="none" stroke="#fff" stroke-opacity=".28" stroke-width=".9"/>'
                        for ex, ey in [(170, cy - 168), (214, cy - 120), (205, cy - 60), (150, cy + 120), (120, cy + 160), (176, cy + 96)])
        spots = "".join(f'<circle cx="{X(x)}" cy="{_f(y)}" r="{r}" fill="#fff" fill-opacity=".55"/>'
                        for x, y, r in [(196, cy - 150, 5), (212, cy - 118, 3.5), (150, cy + 140, 4), (168, cy + 112, 2.6)])
        return (f'<path d="{up}" fill="url(#bfu)" stroke="#F5D0FE" stroke-opacity=".75" stroke-width="1.2"/>'
                f'<path d="{lo}" fill="url(#bfl)" stroke="#F5D0FE" stroke-opacity=".7" stroke-width="1.2"/>{veins}{spots}')
    defs = (f'<radialGradient id="bfu" gradientUnits="userSpaceOnUse" cx="{cx}" cy="{cy}" r="230"><stop offset=".3" stop-color="{VIO}" stop-opacity=".25"/>'
            f'<stop offset=".7" stop-color="{PINK}" stop-opacity=".5"/><stop offset="1" stop-color="{BLUE}" stop-opacity=".75"/></radialGradient>'
            f'<radialGradient id="bfl" gradientUnits="userSpaceOnUse" cx="{cx}" cy="{cy}" r="200"><stop offset=".3" stop-color="{VIO}" stop-opacity=".2"/>'
            f'<stop offset=".75" stop-color="{BLUE}" stop-opacity=".5"/><stop offset="1" stop-color="{PINK}" stop-opacity=".7"/></radialGradient>')
    svg = (f'<defs>{defs}<filter id="bfglow" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="4" result="b"/>'
           f'<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>'
           f'<g class="bfo"><g class="bff" filter="url(#bfglow)">{side(-1)}{side(1)}</g></g>')
    css = (f".bfo{{transform-box:view-box;transform-origin:{cx}px {cy}px;transform:scale(.15);animation:bfopen 1.6s cubic-bezier(.16,1,.3,1) .3s forwards}}"
           "@keyframes bfopen{to{transform:scale(1)}}"
           f".bff{{transform-box:view-box;transform-origin:{cx}px {cy}px;animation:bff 2.6s ease-in-out 1.9s infinite}}"
           "@keyframes bff{0%,100%{transform:scaleX(1)}50%{transform:scaleX(.74)}}"
           "@media (prefers-reduced-motion: reduce){.bfo,.bff{animation:none;transform:none}}")
    return svg, css


# ---------------------------------------------------------------- 4. dragon
def dragon(cx, cy, R, wk):
    body, roots = "", {}
    for s in (-1, 1):
        X = lambda v: cx + s * v
        root = (X(40), cy - 34)
        wrist = (X(168), cy - 150)
        tips = [(X(242), cy - 64), (X(222), cy + 36), (X(170), cy + 108), (X(96), cy + 118)]
        end = (X(34), cy + 66)
        roots[s] = root
        pts = [wrist] + tips + [end]
        d = f"M{_f(root[0])} {_f(root[1])}L{_f(wrist[0])} {_f(wrist[1])}L{_f(tips[0][0])} {_f(tips[0][1])}"
        for a, b in zip(pts[1:], pts[2:]):
            mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            qx, qy = mx + (wrist[0] - mx) * .28, my + (wrist[1] - my) * .28   # scalloped edge bends toward the wrist
            d += f"Q{_f(qx)} {_f(qy)} {_f(b[0])} {_f(b[1])}"
        d += "Z"
        bones = (f'<line x1="{_f(root[0])}" y1="{_f(root[1])}" x2="{_f(wrist[0])}" y2="{_f(wrist[1])}" stroke="#E9D5FF" stroke-width="5" stroke-linecap="round"/>'
                 + "".join(f'<line x1="{_f(wrist[0])}" y1="{_f(wrist[1])}" x2="{_f(t[0])}" y2="{_f(t[1])}" stroke="#D8B4FE" stroke-opacity=".85" stroke-width="2.4" stroke-linecap="round"/>' for t in tips)
                 + f'<path d="M{_f(wrist[0])} {_f(wrist[1])}l{_f(s * 6)} -16l{_f(s * 4)} 15z" fill="#F5D0FE"/>')
        body += _wrap(s, "dg", f'<path d="{d}" fill="url(#dgm)" fill-opacity=".9" stroke="{PINK}" stroke-opacity=".55" stroke-width="1.4"/>{bones}')
    defs = (f'<radialGradient id="dgm" gradientUnits="userSpaceOnUse" cx="{cx}" cy="{cy - 60}" r="260"><stop offset=".25" stop-color="#5B21B6"/>'
            f'<stop offset=".7" stop-color="#2A1250"/><stop offset="1" stop-color="#7C1D6F"/></radialGradient>')
    svg = (f'<defs>{defs}<filter id="dgglow" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="5" result="b"/>'
           f'<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs><g filter="url(#dgglow)">{body}</g>')
    return svg, _anim(roots, "dg", (2, 7), 4.2)


# ---------------------------------------------------------------- 5. owl
def owl(cx, cy, R, wk):
    vals = _norm(wk)
    body, roots = "", {}
    rows = [(16, 1.0, 17, "#6D4C9F", .9), (12, .66, 19, "#8B6BC7", .9), (9, .4, 20, "#B39DDB", .85)]
    for s in (-1, 1):
        vs = vals[:26] if s < 0 else vals[26:52]
        rx, ry = cx + s * 36, cy - 4
        roots[s] = (rx, ry)
        fe = ""
        for n, scale, w, col, op in rows:
            for i in reversed(range(n)):
                t = i / (n - 1)
                a = -46 + t * 122
                L = (120 + 30 * math.sin(math.pi * (1 - t) * .8) + vs[min(25, round(t * 25))] * 26) * scale
                dx, dy = _dir(s, a)
                mx, my = rx + dx * L * .55, ry + dy * L * .55
                ang = math.degrees(math.atan2(dy, dx))
                fe += (f'<ellipse cx="{_f(mx)}" cy="{_f(my)}" rx="{_f(L * .47)}" ry="{w / 2:.1f}" transform="rotate({ang:.1f} {_f(mx)} {_f(my)})" '
                       f'fill="{col}" fill-opacity="{op}" stroke="#F5D0FE" stroke-opacity=".35" stroke-width=".8"/>')
            # pink-tipped primaries
        body += _wrap(s, "ow", fe)
    tufts = ""
    for s in (-1, 1):
        bx, by = cx + s * 58, cy - R + 18
        for j, (a, L) in enumerate([(-74, 58), (-90, 66), (-106, 50)]):
            aa = a if s > 0 else -180 - a
            r = math.radians(aa)
            dx, dy = math.cos(r), math.sin(r)
            tufts += (f'<path d="{_feather(bx, by, dx, dy, L, 9)}" fill="#8B6BC7" stroke="#F5D0FE" stroke-opacity=".5" stroke-width=".9"/>')
    tufts = f'<g class="owt">{tufts}</g>'
    css = (_anim(roots, "ow", (1.5, 4), 5.6)
           + f".owt{{transform-box:view-box;transform-origin:{cx}px {cy - R + 20}px;animation:owt 3.2s ease-in-out infinite}}"
           "@keyframes owt{0%,100%{transform:scaleY(1)}50%{transform:scaleY(1.07)}}"
           "@media (prefers-reduced-motion: reduce){.owt{animation:none}}")
    return f'<g>{body}</g>', css, tufts


def wings(style, cx, cy, R, wk, **kw):
    """returns (behind_photo_svg, css, in_front_svg)"""
    if style == "owl":
        return owl(cx, cy, R, wk)
    fn = {"data": data_wings, "phoenix": phoenix, "butterfly": butterfly, "dragon": dragon,
          "wolf": wolf_fur, "wolfgeo": wolf_geo, "wolfgeo2": wolf_geo2, "wolfline": wolf_line, "wolflineeyes": lambda *a, **k: wolf_line(*a, eyes=True, **k)}[style]
    svg, css = fn(cx, cy, R, wk, **kw)
    return svg, css, ""


# ---------------------------------------------------------------- 6. wolf (fur): ears + a fur ruff around the photo
def wolf_fur(cx, cy, R, wk):
    vals = _norm(wk)
    ruff = ""
    n = 52
    for layer, (base, extra, op, col) in enumerate([(30, 40, .55, "url(#wfa)"), (18, 26, .85, "url(#wfb)")]):
        for i in range(n):
            t = i / (n - 1)
            a = math.radians(-35 + t * 250)          # from upper-right, round the bottom, to upper-left
            v = vals[i]
            L = base + extra * v + (22 if 70 < math.degrees(a) < 110 else 0) * (1 - layer * .4)   # longer chin fur
            r0 = R - 6
            dx, dy = math.cos(a), math.sin(a)
            w = 7 if layer == 0 else 5
            ruff += f'<path d="{_feather(cx + dx * r0, cy + dy * r0, dx, dy, L + 12, w)}" fill="{col}" fill-opacity="{op}"/>'
    ears = ""
    for s in (-1, 1):
        X = lambda v: _f(cx + s * v)
        outer = f"M{X(28)} {_f(cy - R + 6)}L{X(92)} {_f(cy - R - 92)}L{X(118)} {_f(cy - R + 46)}Z"
        inner = f"M{X(48)} {_f(cy - R + 8)}L{X(90)} {_f(cy - R - 62)}L{X(104)} {_f(cy - R + 34)}Z"
        tuft = "".join(f'<path d="{_feather(cx + s * (70 + j * 8), cy - R + 10, s * .2, -1, 26 + j * 4, 3)}" fill="#F5D0FE" fill-opacity=".6"/>' for j in range(3))
        k = "L" if s < 0 else "R"
        ears += (f'<g class="wfe{k}" style="transform-origin:{X(80)}px {_f(cy - R + 20)}px">'
                 f'<path d="{outer}" fill="#2A1A4A" stroke="url(#wfa)" stroke-width="2.2" stroke-linejoin="round"/>'
                 f'<path d="{inner}" fill="url(#wfi)" fill-opacity=".75"/>{tuft}</g>')
    defs = (f'<linearGradient id="wfa" gradientUnits="userSpaceOnUse" x1="{cx}" y1="{cy - R}" x2="{cx}" y2="{cy + R + 80}">'
            f'<stop offset="0" stop-color="{BLUE}"/><stop offset=".5" stop-color="{VIO}"/><stop offset="1" stop-color="{PINK}"/></linearGradient>'
            f'<linearGradient id="wfb" gradientUnits="userSpaceOnUse" x1="{cx}" y1="{cy - R}" x2="{cx}" y2="{cy + R + 60}">'
            f'<stop offset="0" stop-color="#C4B5FD"/><stop offset="1" stop-color="#F5D0FE"/></linearGradient>'
            f'<linearGradient id="wfi" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="{PINK}"/><stop offset="1" stop-color="{VIO}" stop-opacity=".3"/></linearGradient>'
            f'<filter id="wfglow" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="4" result="b"/>'
            f'<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>')
    svg = (f'<defs>{defs}</defs><g filter="url(#wfglow)"><g class="wfr">{ruff}</g>{ears}</g>')
    css = (f".wfr{{transform-box:view-box;transform-origin:{cx}px {cy}px;transform:scale(.6);opacity:0;"
           "animation:wfin 1.4s cubic-bezier(.16,1,.3,1) .3s forwards,wfbr 4.5s ease-in-out 1.8s infinite}"
           "@keyframes wfin{to{transform:scale(1);opacity:1}}@keyframes wfbr{0%,100%{transform:scale(1)}50%{transform:scale(1.035)}}"
           ".wfeL,.wfeR{transform-box:view-box;animation:wfe 6s ease-in-out 2s infinite}"
           ".wfeR{animation-delay:2.25s}"
           "@keyframes wfe{0%,82%,100%{transform:rotate(0)}86%{transform:rotate(-7deg)}90%{transform:rotate(3deg)}94%{transform:rotate(0)}}"
           "@media (prefers-reduced-motion: reduce){.wfr,.wfeL,.wfeR{animation:none;transform:none;opacity:1}}")
    return svg, css


# ---------------------------------------------------------------- 7. wolf (geometric): low-poly head, glowing eyes
def wolf_geo(cx, cy, R, wk):
    P = {}
    for s in (-1, 1):
        k = "l" if s < 0 else "r"
        for name, (x, y) in {"tip": (108, -218), "ein": (44, -128), "eout": (156, -100), "cheek": (182, 4),
                             "jaw": (126, 112), "eye": (128, -58), "brow": (70, -150)}.items():
            P[name + k] = (cx + s * x, cy + y)
    P["chin"], P["nose"], P["top"] = (cx, cy + 190), (cx, cy + 160), (cx, cy - 140)
    outline = ["top", "einr", "tipr", "eoutr", "cheekr", "jawr", "chin", "jawl", "cheekl", "eoutl", "tipl", "einl"]
    d = "M" + "L".join(f"{_f(P[p][0])} {_f(P[p][1])}" for p in outline) + "Z"
    facets = [("tipl", "browl"), ("tipr", "browr"), ("browl", "eyel"), ("browr", "eyer"), ("eoutl", "eyel"), ("eoutr", "eyer"),
              ("eyel", "cheekl"), ("eyer", "cheekr"), ("eyel", "jawl"), ("eyer", "jawr"), ("jawl", "nose"), ("jawr", "nose"),
              ("browl", "top"), ("browr", "top"), ("einl", "browl"), ("einr", "browr")]
    lines = "".join(f'<line x1="{_f(P[a][0])}" y1="{_f(P[a][1])}" x2="{_f(P[b][0])}" y2="{_f(P[b][1])}"/>' for a, b in facets)
    shades = ""
    for tri, op in [(("tipl", "einl", "browl"), .55), (("tipr", "einr", "browr"), .55), (("eoutl", "eyel", "cheekl"), .35),
                    (("eoutr", "eyer", "cheekr"), .35), (("jawl", "nose", "chin"), .45), (("jawr", "nose", "chin"), .3)]:
        shades += f'<path d="M{"L".join(f"{_f(P[p][0])} {_f(P[p][1])}" for p in tri)}Z" fill="{PINK}" fill-opacity="{op * .35:.2f}"/>'
    eyes = ""
    for s in (-1, 1):
        k = "l" if s < 0 else "r"
        ex, ey = P["eye" + k]
        eye = (f"M{_f(ex - s * 22)} {_f(ey + 4)}Q{_f(ex)} {_f(ey - 14)} {_f(ex + s * 20)} {_f(ey - 6)}"
               f"Q{_f(ex + s * 2)} {_f(ey + 10)} {_f(ex - s * 22)} {_f(ey + 4)}Z")
        eyes += (f'<g class="wge" style="transform-origin:{_f(ex)}px {_f(ey)}px"><path d="{eye}" fill="#7DF9FF" filter="url(#wgglow)"/>'
                 f'<path d="{eye}" fill="#E0FFFF"/></g>')
    nose = f'<path d="M{_f(cx - 16)} {_f(cy + 150)}L{_f(cx + 16)} {_f(cy + 150)}L{_f(cx)} {_f(cy + 170)}Z" fill="#1A1030" stroke="url(#wgs)" stroke-width="1.5"/>'
    defs = (f'<linearGradient id="wgs" gradientUnits="userSpaceOnUse" x1="{cx - 180}" y1="{cy - 220}" x2="{cx + 180}" y2="{cy + 190}">'
            f'<stop offset="0" stop-color="{BLUE}"/><stop offset=".5" stop-color="{VIO}"/><stop offset="1" stop-color="{PINK}"/></linearGradient>'
            f'<radialGradient id="wgf" gradientUnits="userSpaceOnUse" cx="{cx}" cy="{cy}" r="230"><stop offset=".4" stop-color="#1A1030"/>'
            f'<stop offset="1" stop-color="#2E1A5C"/></radialGradient>'
            f'<filter id="wgglow" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="5"/></filter>')
    svg = (f'<defs>{defs}</defs><g class="wgh"><path d="{d}" fill="url(#wgf)" fill-opacity=".92"/>{shades}'
           f'<g stroke="url(#wgs)" stroke-opacity=".45" stroke-width="1">{lines}</g>'
           f'<path class="wgo" d="{d}" fill="none" stroke="url(#wgs)" stroke-width="2.2" stroke-linejoin="round" pathLength="100"/>'
           f'<path class="wgrun" d="{d}" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" pathLength="100" stroke-dasharray="6 94"/>'
           f'{nose}</g>{eyes}')
    css = (f".wgh{{opacity:0;animation:wgin 1.2s ease-out .2s forwards}}@keyframes wgin{{to{{opacity:1}}}}"
           ".wgo{stroke-dasharray:100;stroke-dashoffset:100;animation:wgdraw 2s ease-out .2s forwards}@keyframes wgdraw{to{stroke-dashoffset:0}}"
           ".wgrun{opacity:.8;animation:wgrun 7s linear 2.2s infinite;stroke-dashoffset:100}@keyframes wgrun{to{stroke-dashoffset:0}}"
           ".wge{transform-box:view-box;opacity:0;animation:wgeo .6s ease-out 1.8s forwards,wgblink 5s ease-in-out 3s infinite}"
           "@keyframes wgeo{to{opacity:1}}@keyframes wgblink{0%,90%,100%{transform:scaleY(1)}94%{transform:scaleY(.1)}}"
           "@media (prefers-reduced-motion: reduce){.wgh,.wgo,.wgrun,.wge{animation:none;opacity:1;stroke-dashoffset:0;transform:none}.wgrun{display:none}}")
    return svg, css


# ---------------------------------------------------------------- 8. wolf (geometric, real anatomy)
# Front view of a wolf head as low-poly facets. The photo covers the forehead and eyes' inner area, so the
# parts that make it read as a wolf sit outside it: tall wide-set ears, slanted eyes with a dark mask,
# a cheek ruff that flares out in spikes, and a long narrow muzzle with the nose pad below the photo.
WOLF_PTS = {   # right half, (x from centre, y from centre); mirrored for the left
    "E1": (122, -224), "E2": (182, -92), "E3": (58, -122), "I1": (120, -194), "I2": (156, -106), "I3": (80, -116),
    "B": (84, -104), "EI": (106, -60), "EO": (162, -88), "U": (132, -22),
    "C1": (204, -34), "C2": (232, 14), "C3": (200, 38), "C4": (222, 84), "C5": (184, 92), "C6": (196, 140), "C7": (146, 128),
    "P": (128, 46), "J": (104, 156), "MS": (58, 116), "LS": (40, 196), "NR": (28, 178),
}


def wolf_geo2(cx, cy, R, wk):
    def p(n, s):
        if n in ("T", "MC", "NT", "NB", "CH"):
            return {"T": (cx, cy - 130), "MC": (cx, cy + 112), "NT": (cx, cy + 176), "NB": (cx, cy + 210), "CH": (cx, cy + 228)}[n]
        x, y = WOLF_PTS[n]
        return cx + s * x, cy + y

    # (points, shade 0 = darkest .. 1 = lightest, group) ; group sets the fade-in order
    faces = [
        (("E1", "E2", "E3"), .35, 0), (("I1", "I2", "I3"), .95, 0),
        (("T", "E3", "B"), .7, 1), (("E3", "B", "E2"), .5, 1), (("B", "EI", "EO"), .55, 1), (("B", "EO", "E2"), .4, 1),
        (("E2", "EO", "C1"), .3, 2), (("EO", "C1", "C2"), .45, 2), (("EO", "C2", "C3"), .25, 2), (("EO", "C3", "U"), .35, 2),
        (("U", "C3", "P"), .5, 2), (("P", "C3", "C4"), .3, 3), (("P", "C4", "C5"), .5, 3), (("P", "C5", "C6"), .22, 3),
        (("P", "C6", "C7"), .4, 3), (("P", "C7", "J"), .3, 3), (("P", "J", "MS"), .45, 3), (("U", "P", "MS"), .6, 2),
        (("MC", "MS", "NR", "NT"), .85, 4), (("MS", "J", "LS"), .3, 4), (("MS", "LS", "NR"), .55, 4),
        (("LS", "J", "CH"), .2, 5), (("LS", "NB", "CH"), .6, 5),
    ]
    lo, hi = (26, 16, 56), (196, 168, 255)          # dark violet -> light lavender
    col = lambda t: "#%02x%02x%02x" % tuple(round(a + (b - a) * t) for a, b in zip(lo, hi))
    body = ""
    for s in (-1, 1):
        for pts, sh, g in faces:
            xy = [p(n, s) for n in pts]
            if pts[0] in ("I1",):   # inner ear: pink
                fill = PINK
                op = .55
            else:
                fill, op = col(sh), .92
            d = "M" + "L".join(f"{_f(x)} {_f(y)}" for x, y in xy) + "Z"
            body += f'<path class="wgf g{g}" d="{d}" fill="{fill}" fill-opacity="{op}"/>'
    # outline of the whole head (for the drawn-on line and the running light)
    order = ["E1", "E2", "C1", "C2", "C3", "C4", "C5", "C6", "C7", "J"]
    right = [p(n, 1) for n in order]
    left = [p(n, -1) for n in reversed(order)]
    outline = ([p("T", 1)] + [p("E3", 1)] + right + [p("LS", 1), p("CH", 1), p("LS", -1)] + left + [p("E3", -1)])
    od = "M" + "L".join(f"{_f(x)} {_f(y)}" for x, y in outline) + "Z"
    # eyes: almond shape rising to the outer corner, amber iris, round pupil, dark rim and a tear mark
    eyes = ""
    for s in (-1, 1):
        ix, iy = cx + s * 106, cy - 60     # inner corner (lower)
        ox, oy = cx + s * 162, cy - 88     # outer corner (higher)
        mx, my = (ix + ox) / 2, (iy + oy) / 2
        nx, ny = (oy - iy), -(ox - ix)     # normal to the eye line
        ln = math.hypot(nx, ny); nx, ny = nx / ln * s, ny / ln * s
        if ny > 0: nx, ny = -nx, -ny       # make the normal point up
        top = (mx + nx * 15, my + ny * 15)
        bot = (mx - nx * 10, my - ny * 10)
        eye = (f"M{_f(ix)} {_f(iy)}Q{_f(top[0])} {_f(top[1])} {_f(ox)} {_f(oy)}"
               f"Q{_f(bot[0])} {_f(bot[1])} {_f(ix)} {_f(iy)}Z")
        icx, icy = mx - s * 2 + nx * 2, my + ny * 2
        eyes += (f'<path d="M{_f(ix + s * 2)} {_f(iy + 2)}Q{_f(ix - s * 6)} {_f(iy + 26)} {_f(ix - s * 22)} {_f(iy + 52)}'
                 f'L{_f(ix - s * 12)} {_f(iy + 50)}Q{_f(ix + s * 2)} {_f(iy + 24)} {_f(ix + s * 10)} {_f(iy + 4)}Z" fill="#0B0716" fill-opacity=".85"/>'
                 f'<path d="{eye}" fill="#0B0716" stroke="#0B0716" stroke-width="7" stroke-linejoin="round"/>'
                 f'<g class="wge" style="transform-origin:{_f(mx)}px {_f(my)}px">'
                 f'<clipPath id="wgec{"L" if s < 0 else "R"}"><path d="{eye}"/></clipPath>'
                 f'<path d="{eye}" fill="#FFB547" filter="url(#wgglow)" opacity=".7"/>'
                 f'<g clip-path="url(#wgec{"L" if s < 0 else "R"})"><path d="{eye}" fill="#2A1A0A"/>'
                 f'<circle cx="{_f(icx)}" cy="{_f(icy)}" r="11" fill="url(#wgiris)"/>'
                 f'<circle cx="{_f(icx)}" cy="{_f(icy)}" r="4.6" fill="#0B0716"/>'
                 f'<circle cx="{_f(icx + 3)}" cy="{_f(icy - 3.5)}" r="1.8" fill="#fff" fill-opacity=".9"/></g></g>')
    # nose pad + mouth
    nose = (f'<path d="M{_f(cx - 30)} {_f(cy + 178)}L{_f(cx + 30)} {_f(cy + 178)}L{_f(cx + 24)} {_f(cy + 194)}L{_f(cx)} {_f(cy + 208)}'
            f'L{_f(cx - 24)} {_f(cy + 194)}Z" fill="#0B0716" stroke="url(#wgs)" stroke-width="1.6" stroke-linejoin="round"/>'
            f'<path d="M{_f(cx - 18)} {_f(cy + 182)}L{_f(cx + 18)} {_f(cy + 182)}L{_f(cx)} {_f(cy + 188)}Z" fill="#fff" fill-opacity=".35"/>'
            f'<path d="M{_f(cx)} {_f(cy + 208)}L{_f(cx)} {_f(cy + 216)}M{_f(cx - 30)} {_f(cy + 210)}L{_f(cx)} {_f(cy + 216)}L{_f(cx + 30)} {_f(cy + 210)}" '
            f'fill="none" stroke="#0B0716" stroke-width="2" stroke-linecap="round"/>')
    defs = (f'<linearGradient id="wgs" gradientUnits="userSpaceOnUse" x1="{cx - 230}" y1="{cy - 224}" x2="{cx + 230}" y2="{cy + 228}">'
            f'<stop offset="0" stop-color="{BLUE}"/><stop offset=".5" stop-color="{VIO}"/><stop offset="1" stop-color="{PINK}"/></linearGradient>'
            f'<filter id="wgglow" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="4"/></filter>'
            f'<radialGradient id="wgiris"><stop offset=".3" stop-color="#FFE08A"/><stop offset=".75" stop-color="#F59E0B"/><stop offset="1" stop-color="#B45309"/></radialGradient>'
            f'<filter id="wgsoft" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="10"/></filter>')
    svg = (f'<defs>{defs}</defs>'
           f'<path d="{od}" fill="{VIO}" fill-opacity=".35" filter="url(#wgsoft)" class="wgh"/>'
           f'<g stroke="url(#wgs)" stroke-opacity=".55" stroke-width=".9" stroke-linejoin="round">{body}</g>'
           f'<path class="wgo" d="{od}" fill="none" stroke="url(#wgs)" stroke-width="2.2" stroke-linejoin="round" pathLength="100"/>'
           f'<path class="wgrun" d="{od}" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" pathLength="100" stroke-dasharray="5 95"/>'
           f'<g class="wgh">{nose}</g>')   # no eyes: the photo is the face
    css = (".wgh{opacity:0;animation:wgin .8s ease-out 1.6s forwards}@keyframes wgin{to{opacity:1}}"
           ".wgf{opacity:0;animation:wgin .5s ease-out forwards}"
           + "".join(f".g{g}{{animation-delay:{.3 + g * .2:.1f}s}}" for g in range(6)) +
           ".wgo{stroke-dasharray:100;stroke-dashoffset:100;animation:wgdraw 2s ease-out .2s forwards}@keyframes wgdraw{to{stroke-dashoffset:0}}"
           ".wgrun{opacity:0;stroke-dashoffset:100;animation:wgrun 8s linear 2.4s infinite}@keyframes wgrun{0%{opacity:.85;stroke-dashoffset:100}100%{opacity:.85;stroke-dashoffset:0}}"
           ".wge{transform-box:view-box;opacity:0;animation:wgin .6s ease-out 2s forwards,wgblink 5s ease-in-out 3.5s infinite}"
           "@keyframes wgblink{0%,90%,100%{transform:scaleY(1)}94%{transform:scaleY(.1)}}"
           "@media (prefers-reduced-motion: reduce){.wgh,.wgf,.wge{animation:none;opacity:1;transform:none}.wgo{animation:none;stroke-dashoffset:0}.wgrun{display:none}}")
    return svg, css


# ---------------------------------------------------------------- 9. wolf (line art): proper wolf shape, drawn as glowing lines
def wolf_line(cx, cy, R, wk, eyes=False, scale=(1, 1)):
    # lower jaw of a real wolf seen from the front: fur tufts hang off the jaw, the muzzle ends flat with the nose at the bottom
    LOCAL = {"F1": (90, 190), "F2": (76, 174), "F3": (64, 204), "F4": (50, 186), "LS": (38, 206), "MB": (28, 222)}

    sx, sy = scale          # stretch the shape itself (not a transform), so the outline animation stays whole
    X = lambda dx: cx + dx * sx
    Y = lambda dy: cy + dy * sy

    def p(n, s):
        if n in ("T", "MC", "NT", "NB"):
            return {"T": (cx, Y(-130)), "MC": (cx, Y(112)), "NT": (cx, Y(176)), "NB": (cx, Y(208))}[n]
        x, y = LOCAL.get(n) or WOLF_PTS[n]
        return X(s * x), Y(y)
    faces = [("E1", "E2", "E3"), ("T", "E3", "B"), ("E3", "B", "E2"), ("B", "EI", "EO"), ("B", "EO", "E2"),
             ("E2", "EO", "C1"), ("EO", "C1", "C2"), ("EO", "C2", "C3"), ("EO", "C3", "U"), ("U", "C3", "P"),
             ("P", "C3", "C4"), ("P", "C4", "C5"), ("P", "C5", "C6"), ("P", "C6", "C7"), ("P", "C7", "J"),
             ("P", "J", "MS"), ("U", "P", "MS"), ("MC", "MS", "NR", "NT"),
             ("J", "F1", "F2"), ("J", "F2", "F4", "MS"), ("F2", "F3", "F4"), ("MS", "F4", "LS"), ("MS", "LS", "NR"), ("NR", "LS", "MB")]
    edges = set()
    for s in (-1, 1):
        for f in faces:
            pts = [p(n, s) for n in f]
            for a, b in zip(pts, pts[1:] + pts[:1]):
                edges.add(tuple(sorted((tuple(round(v, 1) for v in a), tuple(round(v, 1) for v in b)))))
    lines = "".join(f'<line x1="{_f(a[0])}" y1="{_f(a[1])}" x2="{_f(b[0])}" y2="{_f(b[1])}"/>' for a, b in edges)
    order = ["E1", "E2", "C1", "C2", "C3", "C4", "C5", "C6", "C7", "J", "F1", "F2", "F3", "F4", "LS", "MB"]
    outline = ([p("T", 1), p("E3", 1)] + [p(n, 1) for n in order]
               + [p(n, -1) for n in reversed(order)] + [p("E3", -1)])
    od = "M" + "L".join(f"{_f(x)} {_f(y)}" for x, y in outline) + "Z"
    inner_ear = "".join(f'<path d="M{"L".join(f"{_f(x)} {_f(y)}" for x, y in [p("I1", s), p("I2", s), p("I3", s)])}Z" '
                        f'fill="{PINK}" fill-opacity=".14" stroke="{PINK}" stroke-opacity=".5" stroke-width="1"/>' for s in (-1, 1))
    nose = (f'<path d="M{_f(X(-30))} {_f(Y(178))}L{_f(X(30))} {_f(Y(178))}L{_f(X(24))} {_f(Y(194))}L{_f(cx)} {_f(Y(208))}'
            f'L{_f(X(-24))} {_f(Y(194))}Z" fill="#120E24" stroke="url(#wls)" stroke-width="1.8" stroke-linejoin="round"/>'
            f'<path d="M{_f(cx)} {_f(Y(208))}L{_f(cx)} {_f(Y(213))}" '
            f'fill="none" stroke="url(#wls)" stroke-width="1.4" stroke-linecap="round" stroke-opacity=".8"/>')
    eye_svg = ""
    if eyes:   # thin glowing slits, rising to the outer corner
        for s in (-1, 1):
            ix, iy, ox, oy = X(s * 106), Y(-60), X(s * 162), Y(-88)
            mx, my = (ix + ox) / 2, (iy + oy) / 2
            e = (f"M{_f(ix)} {_f(iy)}Q{_f(mx - s * 6)} {_f(my - 13)} {_f(ox)} {_f(oy)}"
                 f"Q{_f(mx + s * 6)} {_f(my + 7)} {_f(ix)} {_f(iy)}Z")
            eye_svg += (f'<g class="wle" style="transform-origin:{_f(mx)}px {_f(my)}px"><path d="{e}" fill="#BFF4FF" filter="url(#wlglow)"/>'
                        f'<path d="{e}" fill="#F0FCFF"/></g>')
    defs = (f'<linearGradient id="wls" gradientUnits="userSpaceOnUse" x1="{X(-230):.0f}" y1="{Y(-224):.0f}" x2="{X(230):.0f}" y2="{Y(228):.0f}">'
            f'<stop offset="0" stop-color="{BLUE}"/><stop offset=".5" stop-color="{VIO}"/><stop offset="1" stop-color="{PINK}"/></linearGradient>'
            f'<filter id="wlglow" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="4"/></filter>')
    svg = (f'<defs>{defs}</defs>'
           f'<path class="wlh" d="{od}" fill="#1A1033" fill-opacity=".55"/>'
           f'<g class="wlh" stroke="url(#wls)" stroke-opacity=".32" stroke-width=".9">{lines}</g>'
           f'<g class="wlh">{inner_ear}</g>'
           f'<path class="wlo" d="{od}" fill="none" stroke="url(#wls)" stroke-width="2.4" stroke-linejoin="round" pathLength="100"/>'
           f'<path class="wlrun" d="{od}" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" pathLength="100" stroke-dasharray="5 95"/>'
           f'<g class="wlh">{nose}</g>{eye_svg}')
    css = (".wlh{opacity:0;animation:wlin .9s ease-out 1.2s forwards}@keyframes wlin{to{opacity:1}}"
           ".wlo{stroke-dasharray:100;stroke-dashoffset:100;animation:wldraw 2s ease-out .2s forwards}@keyframes wldraw{to{stroke-dashoffset:0}}"
           ".wlrun{opacity:0;stroke-dashoffset:100;animation:wlrun 8s linear 2.4s infinite}@keyframes wlrun{0%{opacity:.85;stroke-dashoffset:100}100%{opacity:.85;stroke-dashoffset:0}}"
           ".wle{transform-box:view-box;opacity:0;animation:wlin .6s ease-out 2s forwards,wlblink 5s ease-in-out 3.5s infinite}"
           "@keyframes wlblink{0%,90%,100%{transform:scaleY(1)}94%{transform:scaleY(.1)}}"
           "@media (prefers-reduced-motion: reduce){.wlh,.wle{animation:none;opacity:1;transform:none}.wlo{animation:none;stroke-dashoffset:0}.wlrun{display:none}}")
    return svg, css
