"""Draw the profile activity cards (contribution graph, stats, languages, recent activity)
from live GitHub data, in the aurora style. Run daily by a GitHub Action.

Usage: python render.py OUT_DIR [data.json]
Without data.json it fetches from the GitHub GraphQL API using $GITHUB_TOKEN.
"""
import datetime as dt
import html
import json
import os
import sys
import urllib.request
from collections import Counter

USER = "AmarSai01"
LIVE_PROJECTS = 5  # houseprice-insight, vehicle-damage-detection, campusnex, civicintent, tokentrim
F = "'Segoe UI Variable Display','Segoe UI',system-ui,-apple-system,Helvetica,Arial,sans-serif"
INK, MUTE, CARD = "#F2EEFF", "#A59EC0", "#0A0814"
RAMP = ["#1A1530", "#3B2A7A", "#6E46E0", "#B45CF0", "#FF6FDC"]  # empty -> busiest
LANG_COLORS = ["#8B5CF6", "#FF4FD8", "#4F7DFF", "#22D3EE", "#34D399", "#FFB547", "#6B6485"]
LANG_NAMES = {"PLpgSQL": "SQL", "TSQL": "SQL", "PLSQL": "SQL"}  # show database code under the name recruiters know

QUERY = """query($login:String!){user(login:$login){
 contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}
 publicRepos: repositories(ownerAffiliations:OWNER,privacy:PUBLIC,isFork:false){totalCount}
 repositories(first:100,ownerAffiliations:OWNER,isFork:false){nodes{languages(first:10){edges{size node{name}}}}}}}"""
# Languages count every repo I own, private ones too (only byte totals are read, never code).
# The Action needs a read-only token with access to the private repos for that (secret PROFILE_TOKEN).


def fetch():
    token = os.environ.get("PROFILE_TOKEN") or os.environ["GITHUB_TOKEN"]
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-cards"},
    )
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def frame(w, h, glow="#8B5CF6", body=""):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">
<defs><radialGradient id="glow" cx="0" cy="0" r="1"><stop offset="0" stop-color="{glow}" stop-opacity="0.2"/><stop offset="1" stop-color="{glow}" stop-opacity="0"/></radialGradient>
<linearGradient id="edge" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#C4A8FF" stop-opacity="0.4"/><stop offset="0.5" stop-color="#ffffff" stop-opacity="0.05"/><stop offset="1" stop-color="#FF4FD8" stop-opacity="0.3"/></linearGradient></defs>
<style>.rise{{opacity:0;animation:rise .6s ease-out forwards}}@keyframes rise{{from{{opacity:0;transform:translateY(6px)}}to{{opacity:1;transform:none}}}}
.draw{{stroke-dasharray:3000;stroke-dashoffset:3000;animation:draw 2.4s ease-out .2s forwards}}@keyframes draw{{to{{stroke-dashoffset:0}}}}
@media (prefers-reduced-motion: reduce){{.rise{{animation:none;opacity:1}}.draw{{animation:none;stroke-dashoffset:0}}}}</style>
<rect width="{w}" height="{h}" rx="22" fill="{CARD}"/><rect width="{w}" height="{h}" rx="22" fill="url(#glow)"/>
<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="21" fill="none" stroke="url(#edge)" stroke-width="1.5"/>
{body}</svg>'''


def title(x, y, label, sub=""):
    s = f'<text x="{x}" y="{y}" font-family="{F}" font-size="13" letter-spacing="3" fill="#C4A8FF">{html.escape(label)}</text>'
    if sub:
        s += f'<text x="{x}" y="{y+24}" font-family="{F}" font-size="14" fill="{MUTE}">{html.escape(sub)}</text>'
    return s


def level(n, peak):
    if n == 0:
        return 0
    q = n / peak
    return 1 if q <= 0.25 else 2 if q <= 0.5 else 3 if q <= 0.75 else 4


def streaks(days):
    longest = run = 0
    for d in days:
        run = run + 1 if d["contributionCount"] else 0
        longest = max(longest, run)
    current = 0
    rev = list(reversed(days))
    if rev and rev[0]["contributionCount"] == 0:  # today may not have activity yet
        rev = rev[1:]
    for d in rev:
        if not d["contributionCount"]:
            break
        current += 1
    return current, longest


def contrib_card(weeks, total):
    W, H = 1000, 260
    x0, y0, step = 40, 92, 17.2
    days = [d for w in weeks for d in w["contributionDays"]]
    peak = max((d["contributionCount"] for d in days), default=1) or 1
    cells, months, last_month = [], [], None
    for wi, w in enumerate(weeks):
        for d in w["contributionDays"]:
            date = dt.date.fromisoformat(d["date"])
            di = (date.weekday() + 1) % 7  # Sunday first, like GitHub
            lv = level(d["contributionCount"], peak)
            cx, cy = x0 + wi * step, y0 + di * step
            delay = wi * 0.025
            glow = ' filter="url(#soft)"' if lv >= 3 else ""
            cells.append(
                f'<rect class="rise" style="animation-delay:{delay:.2f}s" x="{cx:.1f}" y="{cy:.1f}" width="13" height="13" rx="3.5" fill="{RAMP[lv]}"{glow}>'
                f'<title>{d["date"]}: {d["contributionCount"]} contributions</title></rect>'
            )
            if date.day <= 7 and di == 0 and date.month != last_month:
                months.append(f'<text x="{cx:.1f}" y="{y0-10}" font-family="{F}" font-size="12" fill="{MUTE}">{date.strftime("%b")}</text>')
                last_month = date.month
    legend = "".join(f'<rect x="{W-150+i*18}" y="{H-34}" width="13" height="13" rx="3.5" fill="{c}"/>' for i, c in enumerate(RAMP))
    body = (
        '<defs><filter id="soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="2.2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>'
        + title(40, 44, "CONTRIBUTIONS")
        + f'<text x="{W-40}" y="48" text-anchor="end" font-family="{F}" font-size="26" font-weight="600" fill="{INK}">{total}<tspan font-size="14" font-weight="400" fill="{MUTE}"> in the last year</tspan></text>'
        + "".join(months) + "".join(cells)
        + f'<text x="{W-196}" y="{H-23}" text-anchor="end" font-family="{F}" font-size="12" fill="{MUTE}">Less</text>{legend}'
        + f'<text x="{W-52}" y="{H-23}" font-family="{F}" font-size="12" fill="{MUTE}">More</text>'
    )
    return frame(W, H, "#8B5CF6", body).replace('role="img"', f'role="img" aria-label="{total} contributions in the last year"', 1)


def stats_card(total, current, longest, repos, active):
    W, H = 490, 260
    items = [(str(total), "contributions"), (f"{current}", "current streak (days)") if current else (f"{active}", "active days"),
             (f"{longest}", "longest streak (days)"), (f"{repos}", "public repos"),
             (f"{LIVE_PROJECTS}", "live projects")]
    body = title(32, 44, "AT A GLANCE")
    pos = [(32, 118), (180, 118), (328, 118), (32, 204), (180, 204)]
    for i, ((num, lab), (x, y)) in enumerate(zip(items, pos)):
        body += (f'<g class="rise" style="animation-delay:{0.15*i:.2f}s"><text x="{x}" y="{y}" font-family="{F}" font-size="44" font-weight="300" fill="url(#num)">{num}</text>'
                 f'<text x="{x}" y="{y+24}" font-family="{F}" font-size="13.5" fill="{MUTE}">{lab}</text></g>')
    body = '<defs><linearGradient id="num" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#FFFFFF"/><stop offset="1" stop-color="#E3B8FF"/></linearGradient></defs>' + body
    return frame(W, H, "#FF4FD8", body).replace('role="img"', f'role="img" aria-label="{total} contributions, {active} active days, {current} day streak, {longest} day longest streak, {repos} public repositories, {LIVE_PROJECTS} live projects"', 1)


def langs_card(sizes):
    W, H = 490, 260
    top = sizes.most_common(6)
    other = sum(sizes.values()) - sum(v for _, v in top)
    if other / max(sum(sizes.values()), 1) >= 0.01:
        top.append(("Other", other))
    total = sum(v for _, v in top) or 1
    body = title(32, 44, "LANGUAGES", "share of code across all my repos")
    x, bar = 32, ""
    for i, (name, v) in enumerate(top):
        w = 426 * v / total
        bar += f'<rect class="rise" style="animation-delay:{0.1*i:.2f}s" x="{x:.1f}" y="96" width="{max(w-2,1):.1f}" height="14" rx="4" fill="{LANG_COLORS[i]}"/>'
        x += w
    legend = ""
    for i, (name, v) in enumerate(top):
        cx, cy = (32 if i % 2 == 0 else 262), 150 + (i // 2) * 34
        legend += (f'<g class="rise" style="animation-delay:{0.3+0.08*i:.2f}s"><circle cx="{cx+6}" cy="{cy-5}" r="6" fill="{LANG_COLORS[i]}"/>'
                   f'<text x="{cx+20}" y="{cy}" font-family="{F}" font-size="15" fill="{INK}">{html.escape(name)}</text>'
                   f'<text x="{cx+196}" y="{cy}" text-anchor="end" font-family="{F}" font-size="14" fill="{MUTE}">{100*v/total:.0f}%</text></g>')
    label = ", ".join(f"{n} {100*v/total:.0f}%" for n, v in top)
    return frame(W, H, "#4F7DFF", body + bar + legend).replace('role="img"', f'role="img" aria-label="Languages: {html.escape(label)}"', 1)


def shade(hexc, k):
    """Darken a #RRGGBB colour by factor k (0..1)."""
    r, g, b = (int(hexc[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02X%02X%02X" % (int(r * k), int(g * k), int(b * k))


def langs3d_card(sizes, W=490):
    """A tilted 3D ring that grows in, then turns slowly; the centre cycles through each language.
    W=1000 gives a full-width card with the legend in two columns."""
    wide = W > 600
    H = 290 if wide else 260
    top = sizes.most_common(6)
    other = sum(sizes.values()) - sum(v for _, v in top)
    if other / max(sum(sizes.values()), 1) >= 0.01:
        top.append(("Other", other))
    total = sum(v for _, v in top) or 1
    if wide:   # full-width card: a bigger ring, there is room for it
        cx, cy, R, SW, TILT, DEPTH, LAYERS = 200, 172, 106, 38, 0.52, 20, 16
    else:
        cx, cy, R, SW, TILT, DEPTH, LAYERS = 128, 160, 78, 30, 0.52, 16, 14
    big, small = (27, 12.5) if wide else (21, 10.5)
    pcts = [100 * v / total for _, v in top]

    def ring(colors, tag):
        segs, start = "", 0.0
        for i, pc in enumerate(pcts):
            dash = pc   # true size; the gaps are thin lines drawn on top, shared equally by both neighbours
            segs += (f'<circle r="{R}" fill="none" stroke="{colors[i]}" stroke-width="{SW}" pathLength="100" '
                     f'stroke-dasharray="{dash:.2f} 100" transform="rotate({start * 3.6 - 90:.2f})">'
                     f'<animate attributeName="stroke-dasharray" values="0 100;{dash:.2f} 100" dur="1.1s" '
                     f'begin="{0.15 + 0.12 * i:.2f}s" fill="freeze" calcMode="spline" keySplines=".16 1 .3 1"/>'
                     f'<set attributeName="stroke-dasharray" to="0 100" begin="0s" dur="{0.15 + 0.12 * i:.2f}s"/></circle>')
            start += pc
        gaps, at = "", 0.0
        for pc in pcts:
            gaps += (f'<circle r="{R}" fill="none" stroke="#0A0814" stroke-width="{SW + 1}" pathLength="100" '
                     f'stroke-dasharray="0.45 100" transform="rotate({(at - 0.225) * 3.6 - 90:.2f})" opacity="0">'
                     f'<set attributeName="opacity" to="1" begin="{0.25 + 0.12 * len(pcts):.2f}s" fill="freeze"/></circle>')
            at += pc
        segs += gaps
        return (f'<g class="{tag}"><animateTransform attributeName="transform" type="rotate" from="0" to="360" '
                f'dur="48s" repeatCount="indefinite"/>{segs}</g>')

    side = [shade(LANG_COLORS[i], .42) for i in range(len(top))]
    layers = "".join(f'<g transform="translate({cx} {cy + DEPTH - d * DEPTH / LAYERS:.2f}) scale(1 {TILT})">{ring(side, "spin")}</g>'
                     for d in range(LAYERS))
    face = f'<g transform="translate({cx} {cy}) scale(1 {TILT})">{ring(LANG_COLORS, "spin")}'
    # soft light on the top face and a thin rim line
    face += (f'<circle r="{R}" fill="none" stroke="url(#sheen)" stroke-width="{SW}"/>'
             f'<circle r="{R + SW / 2:.1f}" fill="none" stroke="#fff" stroke-opacity=".18"/></g>')
    shadow = f'<ellipse cx="{cx}" cy="{cy + DEPTH + 10}" rx="{R + 24}" ry="{(R + 24) * TILT * .55:.1f}" fill="#000" fill-opacity=".45" filter="url(#blur)"/>'
    defs = ('<defs><linearGradient id="sheen" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".28"/>'
            '<stop offset=".45" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".25"/></linearGradient>'
            '<filter id="blur" x="-30%" y="-80%" width="160%" height="260%"><feGaussianBlur stdDeviation="7"/></filter></defs>')

    n, T = len(top), 2.6
    P = n * T
    vis = 100 / n
    centre = ""
    for i, (name, v) in enumerate(top):
        centre += (f'<g class="cyc" style="animation-delay:{1.2 + i * T:.1f}s">'
                   f'<text x="{cx}" y="{cy + 3}" text-anchor="middle" font-family="{F}" font-size="{big}" font-weight="700" fill="{INK}">{pcts[i]:.1f}%</text>'
                   f'<text x="{cx}" y="{cy + 3 + small * 1.7:.1f}" text-anchor="middle" font-family="{F}" font-size="{small}" letter-spacing=".5" fill="{LANG_COLORS[i]}">{html.escape(name)}</text></g>')
    centre += (f'<g class="still"><text x="{cx}" y="{cy + 3}" text-anchor="middle" font-family="{F}" font-size="{big}" font-weight="700" fill="{INK}">{n}</text>'
               f'<text x="{cx}" y="{cy + 3 + small * 1.7:.1f}" text-anchor="middle" font-family="{F}" font-size="{small}" fill="{MUTE}">languages</text></g>')

    legend = ""
    for i, (name, v) in enumerate(top):
        if wide:   # two columns of three, wider bars
            lx, y, bw_ = 420 + (i // 3) * 290, 132 + (i % 3) * 46, 236
        else:
            lx, y, bw_ = 262, 104 + i * 26, 176
        legend += (f'<g class="rise" style="animation-delay:{0.3 + 0.08 * i:.2f}s">'
                   f'<rect x="{lx}" y="{y - 10}" width="11" height="11" rx="3" fill="{LANG_COLORS[i]}"/>'
                   f'<text x="{lx + 20}" y="{y}" font-family="{F}" font-size="14" fill="{INK}">{html.escape(name)}</text>'
                   f'<text x="{lx + 20 + bw_}" y="{y}" text-anchor="end" font-family="{F}" font-size="13" fill="{MUTE}">{pcts[i]:.1f}%</text>'
                   f'<rect x="{lx + 20}" y="{y + 8}" width="{bw_}" height="{3 if wide else 2}" rx="1" fill="#fff" fill-opacity=".06"/>'
                   f'<rect class="grow" style="animation-delay:{0.5 + 0.1 * i:.2f}s" x="{lx + 20}" y="{y + 8}" width="{bw_ * pcts[i] / 100:.1f}" height="{3 if wide else 2}" rx="1" fill="{LANG_COLORS[i]}"/></g>')

    css = (f'<style>.cyc{{opacity:0;animation:cyc {P:.1f}s infinite}}'
           f'@keyframes cyc{{0%{{opacity:0}}{vis * .12:.1f}%,{vis * .85:.1f}%{{opacity:1}}{vis:.1f}%,100%{{opacity:0}}}}'
           '.still{opacity:0}.grow{transform-box:fill-box;transform:scaleX(0);animation:grow 1s cubic-bezier(.16,1,.3,1) forwards}'
           '@keyframes grow{to{transform:scaleX(1)}}'
           '@media (prefers-reduced-motion: reduce){.spin{transform:none!important}.cyc{display:none}.still{opacity:1}.grow{animation:none;transform:none}}</style>')
    body = css + defs + title(32, 44, "LANGUAGES", "share of code across all my repos") + shadow + layers + face + centre + legend
    label = ", ".join(f"{nm} {pc:.1f}%" for (nm, _), pc in zip(top, pcts))
    return frame(W, H, "#4F7DFF", body).replace('role="img"', f'role="img" aria-label="Languages: {html.escape(label)}"', 1)


def activity_card(days):
    W, H = 1000, 220
    last = days[-60:]
    vals = [d["contributionCount"] for d in last]
    sm = [sum(vals[max(0, i-2):i+3]) / len(vals[max(0, i-2):i+3]) for i in range(len(vals))]  # 5-day smoothing
    peak = max(sm) or 1
    x0, x1, yb, yt = 40, 960, 180, 70
    pts = [(x0 + (x1-x0)*i/(len(sm)-1), yb - (yb-yt)*v/peak) for i, v in enumerate(sm)]
    path = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        mx = (ax+bx)/2
        path += f" C{mx:.1f},{ay:.1f} {mx:.1f},{by:.1f} {bx:.1f},{by:.1f}"
    area = path + f" L{x1},{yb} L{x0},{yb} Z"
    total60 = sum(vals)
    start = dt.date.fromisoformat(last[0]["date"]).strftime("%d %b")
    end = dt.date.fromisoformat(last[-1]["date"]).strftime("%d %b")
    body = (
        '<defs><linearGradient id="line" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#4F7DFF"/><stop offset="0.5" stop-color="#8B5CF6"/><stop offset="1" stop-color="#FF4FD8"/></linearGradient>'
        '<linearGradient id="fill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#B45CF0" stop-opacity="0.35"/><stop offset="1" stop-color="#B45CF0" stop-opacity="0"/></linearGradient></defs>'
        + title(40, 44, "LAST 60 DAYS")
        + f'<text x="{W-40}" y="48" text-anchor="end" font-family="{F}" font-size="26" font-weight="600" fill="{INK}">{total60}<tspan font-size="14" font-weight="400" fill="{MUTE}"> contributions</tspan></text>'
        + f'<line x1="{x0}" y1="{yb}" x2="{x1}" y2="{yb}" stroke="#ffffff" stroke-opacity="0.08"/>'
        + f'<path class="rise" style="animation-delay:1.2s" d="{area}" fill="url(#fill)"/>'
        + f'<path class="draw" d="{path}" fill="none" stroke="url(#line)" stroke-width="3" stroke-linecap="round"/>'
        + f'<text x="{x0}" y="{yb+24}" font-family="{F}" font-size="12" fill="{MUTE}">{start}</text>'
        + f'<text x="{x1}" y="{yb+24}" text-anchor="end" font-family="{F}" font-size="12" fill="{MUTE}">{end}</text>'
    )
    return frame(W, H, "#8B5CF6", body).replace('role="img"', f'role="img" aria-label="{total60} contributions in the last 60 days"', 1)


# ───────────── three data-science takes on the "at a glance" stats ─────────────
MONO = "'JetBrains Mono','Cascadia Code',Consolas,'SF Mono',Menlo,monospace"
VIO_, PINK_, BLUE_, MINT_, DIM_ = "#C4A8FF", "#FF4FD8", "#4F7DFF", "#34D399", "#6E6890"


def glance(cal, days, repos):
    total = cal["totalContributions"]
    active = sum(1 for d in days if d["contributionCount"])
    current, longest = streaks(days)
    peak = max(days, key=lambda d: d["contributionCount"])
    pdate = dt.date.fromisoformat(peak["date"]).strftime("%b %d")
    weekly = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in cal["weeks"]]
    return dict(total=total, active=active, longest=longest, peak=peak["contributionCount"], pdate=pdate,
                mean=total / max(active, 1), repos=repos, live=LIVE_PROJECTS, weekly=weekly)


def describe_card(g):
    """A Jupyter cell: the call types itself, then pandas-style output rows appear."""
    W, H = 490, 260
    code = "amar.activity.describe()"
    cw = 7.8  # mono advance at 13px
    rows = [("contributions", f"{g['total']}"), ("active_days", f"{g['active']}"), ("mean_per_active_day", f"{g['mean']:.1f}"),
            ("max_in_a_day", f"{g['peak']}  ({g['pdate']})"), ("longest_streak", f"{g['longest']} days"),
            ("public_repos", f"{g['repos']}"), ("live_projects", f"{g['live']}")]
    T0 = 0.4 + len(code) * .06 + .35
    body = (f'<text x="28" y="42" font-family="{MONO}" font-size="13" fill="{VIO_}">In [1]:</text>'
            f'<defs><clipPath id="typed"><rect class="cl" x="90" y="26" width="{len(code) * cw + 6:.0f}" height="22"/></clipPath></defs>'
            f'<text clip-path="url(#typed)" x="92" y="42" font-family="{MONO}" font-size="13" fill="{INK}">amar<tspan fill="{MUTE}">.</tspan>activity<tspan fill="{MUTE}">.</tspan><tspan fill="{BLUE_}">describe</tspan>()</text>'
            f'<rect class="caret" x="92" y="30" width="7" height="15" fill="{PINK_}"/>'
            f'<text x="28" y="74" font-family="{MONO}" font-size="13" fill="{PINK_}" class="rise" style="animation-delay:{T0:.2f}s">Out[1]:</text>'
            f'<g class="rise" style="animation-delay:{T0 + .1:.2f}s"><text x="92" y="74" font-family="{MONO}" font-size="11.5" fill="{DIM_}">stat</text>'
            f'<text x="458" y="74" text-anchor="end" font-family="{MONO}" font-size="11.5" fill="{DIM_}">value</text>'
            f'<rect x="92" y="81" width="366" height="1" fill="#ffffff" fill-opacity=".12"/></g>')
    for i, (k, v) in enumerate(rows):
        y = 100 + i * 21
        hl = k in ("contributions", "mean_per_active_day")
        body += (f'<g class="rise" style="animation-delay:{T0 + .25 + i * .12:.2f}s">'
                 + (f'<rect x="88" y="{y - 14}" width="374" height="20" rx="4" fill="#ffffff" fill-opacity=".035"/>' if i % 2 == 0 else "")
                 + f'<text x="96" y="{y}" font-family="{MONO}" font-size="12.5" fill="{MUTE}">{k}</text>'
                 f'<text x="454" y="{y}" text-anchor="end" font-family="{MONO}" font-size="12.5" font-weight="{700 if hl else 400}" fill="{PINK_ if hl else INK}">{html.escape(v)}</text></g>')
    body += (f'<text class="rise" style="animation-delay:{T0 + 1.2:.2f}s" x="92" y="{100 + len(rows) * 21 + 2}" font-family="{MONO}" font-size="11" fill="{DIM_}">'
             f'dtype: profile · refreshed daily</text>')
    n = len(code)
    css = (f"<style>.cl{{transform-box:fill-box;transform-origin:0 50%;transform:scaleX(0);animation:type {n * .06:.2f}s steps({n}) .4s forwards}}@keyframes type{{to{{transform:scaleX(1)}}}}"
           f".caret{{animation:mv {n * .06:.2f}s steps({n}) .4s forwards,bl 1s steps(1) infinite}}@keyframes mv{{to{{transform:translateX({n * cw:.0f}px)}}}}@keyframes bl{{50%{{opacity:0}}}}"
           "@media (prefers-reduced-motion: reduce){.cl{animation:none;transform:none}.caret{animation:none;display:none}}</style>")
    return frame(W, H, "#8B5CF6", css + body).replace('role="img"', f'role="img" aria-label="At a glance: {g["total"]} contributions, {g["active"]} active days, peak {g["peak"]} in a day, longest streak {g["longest"]} days, {g["repos"]} public repos, {g["live"]} live projects"', 1)


def modelcard_card(g):
    """Me as an ML model card: status pill, training config, eval metrics."""
    W, H = 490, 260
    body = (f'<text x="28" y="40" font-family="{F}" font-size="12" letter-spacing="3" fill="{VIO_}">MODEL CARD</text>'
            f'<text x="28" y="68" font-family="{MONO}" font-size="19" font-weight="700" fill="{INK}">amar<tspan fill="{PINK_}">-v2027</tspan></text>'
            f'<g><rect x="356" y="26" width="106" height="26" rx="13" fill="{MINT_}" fill-opacity=".12" stroke="{MINT_}" stroke-opacity=".5"/>'
            f'<circle class="pulse" cx="374" cy="39" r="4" fill="{MINT_}"/><text x="386" y="44" font-family="{MONO}" font-size="12" fill="{MINT_}">training</text></g>')
    cfg = [("task", "data science · ML · full-stack"), ("epochs", "53 weeks"), ("deployed", f"{g['live']} live apps · {g['repos']} public repos")]
    for i, (k, v) in enumerate(cfg):
        y = 96 + i * 20
        body += (f'<g class="rise" style="animation-delay:{.2 + i * .1:.2f}s"><text x="28" y="{y}" font-family="{MONO}" font-size="12" fill="{DIM_}">{k}</text>'
                 f'<text x="110" y="{y}" font-family="{MONO}" font-size="12" fill="{MUTE}">{html.escape(v)}</text></g>')
    body += f'<rect x="28" y="148" width="434" height="1" fill="#ffffff" fill-opacity=".08"/><text x="28" y="168" font-family="{F}" font-size="11" letter-spacing="2" fill="{DIM_}">EVAL METRICS</text>'
    mets = [("contributions", g["total"], 200, PINK_), ("active_days", g["active"], 53, VIO_), ("peak_day", g["peak"], 25, BLUE_), ("longest_streak", g["longest"], 7, MINT_)]
    for i, (k, v, mx, c) in enumerate(mets):
        x = 28 + i * 110
        body += (f'<g class="rise" style="animation-delay:{.6 + i * .12:.2f}s"><text x="{x}" y="206" font-family="{F}" font-size="28" font-weight="600" fill="{INK}">{v}</text>'
                 f'<text x="{x}" y="224" font-family="{MONO}" font-size="10.5" fill="{MUTE}">{k}</text>'
                 f'<rect x="{x}" y="234" width="92" height="3" rx="1.5" fill="#ffffff" fill-opacity=".07"/>'
                 f'<rect class="grow" style="animation-delay:{.8 + i * .12:.2f}s" x="{x}" y="234" width="{92 * min(v / mx, 1):.0f}" height="3" rx="1.5" fill="{c}"/></g>')
    css = ("<style>.pulse{animation:pl 1.6s ease-in-out infinite}@keyframes pl{50%{opacity:.25}}"
           ".grow{transform-box:fill-box;transform:scaleX(0);animation:gr 1.1s cubic-bezier(.16,1,.3,1) forwards}@keyframes gr{to{transform:scaleX(1)}}"
           "@media (prefers-reduced-motion: reduce){.pulse{animation:none}.grow{animation:none;transform:none}}</style>")
    return frame(W, H, "#FF4FD8", css + body).replace('role="img"', f'role="img" aria-label="Model card amar-v2027, training: {g["total"]} contributions, {g["active"]} active days, peak {g["peak"]}, longest streak {g["longest"]} days, {g["live"]} live apps"', 1)


def tensorboard_card(g):
    """TensorBoard-style scalar panels whose curves draw in."""
    W, H = 490, 260
    wk = g["weekly"]
    cum, s = [], 0
    for v in wk:
        s += v
        cum.append(s)
    panels = [("Weekly contributions", wk, f"best {max(wk)}", PINK_),
              ("Total this year", cum, f"{g['total']}", VIO_)]
    body = f'<text x="28" y="36" font-family="{F}" font-size="12" letter-spacing="3" fill="{VIO_}">MY YEAR IN NUMBERS</text><text x="462" y="36" text-anchor="end" font-family="{F}" font-size="11.5" fill="{DIM_}">last 12 months · updated daily</text>'
    pw, ph = 211, 92
    for i, (name, ser, val, c) in enumerate(panels):
        x, y = 28 + i * (pw + 12), 50
        mx = max(ser) or 1
        pts = [(x + 12 + j * (pw - 24) / (len(ser) - 1), y + ph - 14 - (ph - 44) * v / mx) for j, v in enumerate(ser)]
        d = "M" + " L".join(f"{px:.1f},{py:.1f}" for px, py in pts)
        body += (f'<rect x="{x}" y="{y}" width="{pw}" height="{ph}" rx="10" fill="#ffffff" fill-opacity=".03" stroke="#ffffff" stroke-opacity=".08"/>'
                 f'<text x="{x + 12}" y="{y + 20}" font-family="{F}" font-size="12" fill="{MUTE}">{name}</text>'
                 f'<text x="{x + pw - 12}" y="{y + 20}" text-anchor="end" font-family="{F}" font-size="12" font-weight="700" fill="{c}">{val}</text>'
                 f'<path class="ln" style="animation-delay:{.3 + i * .3:.1f}s" d="{d}" pathLength="1" fill="none" stroke="{c}" stroke-width="1.8" stroke-linejoin="round"/>')
    # bottom row: eval scalars as big numbers
    evals = [("Active days", g["active"], BLUE_), ("Best single day", g["peak"], PINK_), ("Longest streak", g["longest"], MINT_), ("Live apps", g["live"], VIO_)]
    for i, (k, v, c) in enumerate(evals):
        x = 28 + i * 111
        body += (f'<g class="rise" style="animation-delay:{1 + i * .1:.2f}s"><rect x="{x}" y="156" width="101" height="76" rx="10" fill="#ffffff" fill-opacity=".03" stroke="#ffffff" stroke-opacity=".08"/>'
                 f'<text x="{x + 10}" y="176" font-family="{F}" font-size="11.5" fill="{MUTE}">{k}</text>'
                 f'<text x="{x + 10}" y="214" font-family="{F}" font-size="28" font-weight="600" fill="{INK}">{v}</text>'
                 f'<rect x="{x + 10}" y="221" width="24" height="2" fill="{c}"/></g>')
    css = ("<style>.ln{stroke-dasharray:1;stroke-dashoffset:1;animation:ln 2.4s ease-out forwards}@keyframes ln{to{stroke-dashoffset:0}}"
           "@media (prefers-reduced-motion: reduce){.ln{animation:none;stroke-dashoffset:0}}</style>")
    return frame(W, H, "#4F7DFF", css + body).replace('role="img"', f'role="img" aria-label="Training scalars: {g["total"]} contributions over 53 weeks, {g["active"]} active days, peak {g["peak"]}, longest streak {g["longest"]} days, {g["live"]} live apps"', 1)


def _by(days, fmt):
    c = Counter()
    for d in days:
        c[dt.date.fromisoformat(d["date"]).strftime(fmt)] += d["contributionCount"]
    return c


def weekday_card(g, days):
    """Histogram of contributions by weekday, bars grow in, busiest day highlighted."""
    W, H = 490, 260
    order = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    c = _by(days, "%a")
    vals = [c[k] for k in order]
    mx = max(vals) or 1
    best = order[vals.index(mx)]
    full = {"Mon": "Monday", "Tue": "Tuesday", "Wed": "Wednesday", "Thu": "Thursday", "Fri": "Friday", "Sat": "Saturday", "Sun": "Sunday"}[best]
    body = (f'<text x="28" y="36" font-family="{F}" font-size="12" letter-spacing="3" fill="{VIO_}">WHEN I CODE</text>'
            f'<text x="462" y="36" text-anchor="end" font-family="{F}" font-size="11.5" fill="{DIM_}">contributions by day · last 12 months</text>')
    x0, base, bw, gap, hmax = 28, 186, 30, 9, 108
    for i, (k, v) in enumerate(zip(order, vals)):
        x = x0 + i * (bw + gap)
        h = max(hmax * v / mx, 2)
        top = k == best
        body += (f'<rect class="bar" style="animation-delay:{.2 + i * .08:.2f}s" x="{x}" y="{base - h:.1f}" width="{bw}" height="{h:.1f}" rx="5" fill="{PINK_ if top else "#6E46E0"}" fill-opacity="{1 if top else .75}"/>'
                 f'<text class="rise" style="animation-delay:{.6 + i * .08:.2f}s" x="{x + bw / 2}" y="{base - h - 6:.1f}" text-anchor="middle" font-family="{F}" font-size="11" fill="{INK if top else MUTE}">{v}</text>'
                 f'<text x="{x + bw / 2}" y="{base + 18}" text-anchor="middle" font-family="{F}" font-size="11.5" fill="{INK if top else DIM_}">{k}</text>')
    kx = 312
    facts = [(full, "my busiest day to code"), (f"{g['active']}", "active days this year"), (f"{g['mean']:.1f}", "contributions per active day")]
    for i, (v, lab) in enumerate(facts):
        y = 84 + i * 52
        body += (f'<g class="rise" style="animation-delay:{.9 + i * .12:.2f}s"><text x="{kx}" y="{y}" font-family="{F}" font-size="{22 if i else 21}" font-weight="600" fill="{PINK_ if i == 0 else INK}">{v}</text>'
                 f'<text x="{kx}" y="{y + 18}" font-family="{F}" font-size="11.5" fill="{MUTE}">{lab}</text></g>')
    body += f'<rect x="{kx - 16}" y="62" width="1" height="150" fill="#ffffff" fill-opacity=".08"/>'
    css = ("<style>.bar{transform-box:fill-box;transform-origin:50% 100%;transform:scaleY(0);animation:up .9s cubic-bezier(.16,1,.3,1) forwards}@keyframes up{to{transform:scaleY(1)}}"
           "@media (prefers-reduced-motion: reduce){.bar{animation:none;transform:none}}</style>")
    label = "Contributions by weekday: " + ", ".join(f"{k} {v}" for k, v in zip(order, vals)) + f". Busiest day {full}."
    return frame(W, H, "#FF4FD8", css + body).replace('role="img"', f'role="img" aria-label="{label}"', 1)


def months_card(g, days):
    """Busiest months as bars that race out, ranked."""
    W, H = 490, 260
    c = _by(days, "%B %Y")
    top = [(k, v) for k, v in c.most_common(4) if v]
    mx = top[0][1] if top else 1
    cols = [PINK_, "#B45CF0", "#6E46E0", "#4F7DFF"]
    body = (f'<text x="28" y="36" font-family="{F}" font-size="12" letter-spacing="3" fill="{VIO_}">BUSIEST MONTHS</text>'
            f'<text x="462" y="36" text-anchor="end" font-family="{F}" font-size="11.5" fill="{DIM_}">ranked by contributions</text>')
    for i, (k, v) in enumerate(top):
        y = 58 + i * 32
        w = 300 * v / mx
        body += (f'<text x="28" y="{y + 15}" font-family="{F}" font-size="12.5" fill="{INK if i == 0 else MUTE}">{html.escape(k)}</text>'
                 f'<rect x="138" y="{y + 2}" width="300" height="18" rx="6" fill="#ffffff" fill-opacity=".04"/>'
                 f'<rect class="race" style="animation-delay:{.2 + i * .15:.2f}s" x="138" y="{y + 2}" width="{max(w, 4):.1f}" height="18" rx="6" fill="{cols[i]}"/>'
                 f'<text class="rise" style="animation-delay:{.9 + i * .15:.2f}s" x="{min(138 + w + 8, 444):.1f}" y="{y + 15.5}" font-family="{F}" font-size="12" font-weight="600" fill="{INK}">{v}</text>')
    stats = [(f"{g['total']}", "total this year"), (f"{g['peak']}", f"best day · {g['pdate']}"), (f"{g['longest']} days", "longest streak")]
    for i, (v, lab) in enumerate(stats):
        x = 28 + i * 148
        body += (f'<g class="rise" style="animation-delay:{1.3 + i * .1:.2f}s"><text x="{x}" y="222" font-family="{F}" font-size="22" font-weight="600" fill="{INK}">{v}</text>'
                 f'<text x="{x}" y="240" font-family="{F}" font-size="11.5" fill="{MUTE}">{html.escape(lab)}</text></g>')
    body += '<rect x="28" y="196" width="434" height="1" fill="#ffffff" fill-opacity=".08"/>'
    css = ("<style>.race{transform-box:fill-box;transform-origin:0 50%;transform:scaleX(0);animation:race 1.1s cubic-bezier(.16,1,.3,1) forwards}@keyframes race{to{transform:scaleX(1)}}"
           "@media (prefers-reduced-motion: reduce){.race{animation:none;transform:none}}</style>")
    label = "Busiest months: " + ", ".join(f"{k} {v}" for k, v in top)
    return frame(W, H, "#B45CF0", css + body).replace('role="img"', f'role="img" aria-label="{html.escape(label)}"', 1)


def insights_card(g, days):
    """Findings written in plain words from the data, like an analyst's summary."""
    W, H = 490, 260
    wd = _by(days, "%A")
    mo = _by(days, "%B")
    bm, bmv = mo.most_common(1)[0]
    bd = wd.most_common(1)[0][0]
    rows = [("#FF4FD8", f"Busiest month was {bm}", f"{bmv} contributions"),
            ("#B45CF0", f"Favourite day to code: {bd}", f"{wd[bd]} contributions"),
            ("#4F7DFF", f"Best single day: {g['pdate']}", f"{g['peak']} contributions"),
            ("#22D3EE", f"{g['live']} projects are live on the web", f"{g['repos']} public repos"),
            ("#34D399", f"{g['total']} contributions in the last year", f"{g['active']} active days")]
    body = (f'<text x="28" y="36" font-family="{F}" font-size="12" letter-spacing="3" fill="{VIO_}">WHAT THE DATA SAYS</text>'
            f'<text x="462" y="36" text-anchor="end" font-family="{F}" font-size="11.5" fill="{DIM_}">auto-written from my GitHub · daily</text>')
    for i, (c, a, b) in enumerate(rows):
        y = 74 + i * 37
        body += (f'<g class="rise" style="animation-delay:{.3 + i * .35:.2f}s">'
                 f'<rect x="28" y="{y - 17}" width="434" height="30" rx="9" fill="#ffffff" fill-opacity=".03"/>'
                 f'<rect x="28" y="{y - 17}" width="3" height="30" rx="1.5" fill="{c}"/>'
                 f'<text x="44" y="{y + 2}" font-family="{F}" font-size="13.5" fill="{INK}">{html.escape(a)}</text>'
                 f'<text x="452" y="{y + 2}" text-anchor="end" font-family="{F}" font-size="12" fill="{c}">{html.escape(b)}</text></g>')
    label = ". ".join(f"{a}, {b}" for _, a, b in rows)
    return frame(W, H, "#22D3EE", body).replace('role="img"', f'role="img" aria-label="{html.escape(label)}"', 1)


def year_card(g, days):
    """Full-width 'my year in numbers': weekly + running-total curves, busiest months, and KPI tiles."""
    W, H = 1000, 300
    wk = g["weekly"]
    cum, t = [], 0
    for v in wk:
        t += v
        cum.append(t)
    body = (f'<text x="28" y="38" font-family="{F}" font-size="12" letter-spacing="3" fill="{VIO_}">MY YEAR IN NUMBERS</text>'
            f'<text x="972" y="38" text-anchor="end" font-family="{F}" font-size="11.5" fill="{DIM_}">last 12 months · updated daily</text>')
    py, ph = 54, 128

    def panel(x, w, title, val, col):
        return (f'<rect x="{x}" y="{py}" width="{w}" height="{ph}" rx="12" fill="#ffffff" fill-opacity=".03" stroke="#ffffff" stroke-opacity=".08"/>'
                f'<text x="{x + 14}" y="{py + 24}" font-family="{F}" font-size="12.5" fill="{MUTE}">{title}</text>'
                f'<text x="{x + w - 14}" y="{py + 24}" text-anchor="end" font-family="{F}" font-size="12.5" font-weight="700" fill="{col}">{val}</text>')

    def curve(x, w, ser, col, delay, fill_id):
        mx = max(ser) or 1
        pts = [(x + 14 + j * (w - 28) / (len(ser) - 1), py + ph - 16 - (ph - 56) * v / mx) for j, v in enumerate(ser)]
        d = "M" + " L".join(f"{a:.1f},{b:.1f}" for a, b in pts)
        area = d + f" L{pts[-1][0]:.1f},{py + ph - 16} L{pts[0][0]:.1f},{py + ph - 16} Z"
        return (f'<path class="area" style="animation-delay:{delay + 1:.1f}s" d="{area}" fill="url(#{fill_id})"/>'
                f'<path class="ln" style="animation-delay:{delay:.1f}s" d="{d}" pathLength="1" fill="none" stroke="{col}" stroke-width="2" stroke-linejoin="round"/>')

    defs = "<defs>" + "".join(
        f'<linearGradient id="{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{c}" stop-opacity=".28"/><stop offset="1" stop-color="{c}" stop-opacity="0"/></linearGradient>'
        for i, c in (("fa", PINK_), ("fb", VIO_))) + "</defs>"
    # panel 1 and 2: curves
    body += panel(28, 290, "Weekly contributions", f"best week {max(wk)}", PINK_) + curve(28, 290, wk, PINK_, .3, "fa")
    body += panel(330, 290, "Total contributions", f"{g['total']}", VIO_) + curve(330, 290, cum, VIO_, .6, "fb")
    # panel 3: busiest months
    mo = _by(days, "%b %Y")
    top = [(k, v) for k, v in mo.most_common(4) if v]
    mxm = top[0][1] if top else 1
    cols = [PINK_, "#B45CF0", "#6E46E0", BLUE_]
    body += panel(632, 340, "Busiest months", "", INK)
    for i, (k, v) in enumerate(top):
        y = py + 44 + i * 20
        w = 180 * v / mxm
        body += (f'<text x="646" y="{y + 10}" font-family="{F}" font-size="11.5" fill="{INK if i == 0 else MUTE}">{html.escape(k)}</text>'
                 f'<rect x="724" y="{y}" width="180" height="12" rx="4" fill="#ffffff" fill-opacity=".04"/>'
                 f'<rect class="race" style="animation-delay:{.4 + i * .15:.2f}s" x="724" y="{y}" width="{max(w, 4):.1f}" height="12" rx="4" fill="{cols[i]}"/>'
                 f'<text class="rise" style="animation-delay:{1.1 + i * .15:.2f}s" x="{724 + max(w, 4) + 8:.1f}" y="{y + 10}" font-family="{F}" font-size="11.5" font-weight="600" fill="{INK}">{v}</text>')
    # KPI tiles
    kpis = [("Coding days", f"{g['active']}", BLUE_), ("Average per coding day", f"{g['mean']:.1f}", "#22D3EE"),
            ("Best single day", f"{g['peak']}", PINK_, ), ("Longest streak", f"{g['longest']} days", MINT_), ("Live apps", f"{g['live']}", VIO_)]
    tw = (944 - 4 * 12) / 5
    for i, (lab, v, c) in enumerate(kpis):
        x = 28 + i * (tw + 12)
        sub = f" · {g['pdate']}" if lab == "Best single day" else ""
        body += (f'<g class="rise" style="animation-delay:{1.2 + i * .1:.2f}s"><rect x="{x:.1f}" y="196" width="{tw:.1f}" height="78" rx="12" fill="#ffffff" fill-opacity=".03" stroke="#ffffff" stroke-opacity=".08"/>'
                 f'<text x="{x + 14:.1f}" y="218" font-family="{F}" font-size="12" fill="{MUTE}">{lab}{sub}</text>'
                 f'<text x="{x + 14:.1f}" y="254" font-family="{F}" font-size="28" font-weight="600" fill="{INK}">{v}</text>'
                 f'<rect x="{x + 14:.1f}" y="262" width="26" height="2.5" rx="1" fill="{c}"/></g>')
    css = ("<style>.ln{stroke-dasharray:1;stroke-dashoffset:1;animation:ln 2.4s ease-out forwards}@keyframes ln{to{stroke-dashoffset:0}}"
           ".area{opacity:0;animation:fa 1s ease forwards}@keyframes fa{to{opacity:1}}"
           ".race{transform-box:fill-box;transform-origin:0 50%;transform:scaleX(0);animation:race 1.1s cubic-bezier(.16,1,.3,1) forwards}@keyframes race{to{transform:scaleX(1)}}"
           "@media (prefers-reduced-motion: reduce){.ln{animation:none;stroke-dashoffset:0}.area{animation:none;opacity:1}.race{animation:none;transform:none}}</style>")
    label = (f"My year in numbers: {g['total']} contributions, best week {max(wk)}, busiest months "
             + ", ".join(f"{k} {v}" for k, v in top)
             + f"; {g['active']} active days, {g['mean']:.1f} per active day, best day {g['peak']} on {g['pdate']}, longest streak {g['longest']} days, {g['live']} live apps")
    return frame(W, H, "#8B5CF6", css + defs + body).replace('role="img"', f'role="img" aria-label="{html.escape(label)}"', 1)


def main():
    out = sys.argv[1]
    data = json.load(open(sys.argv[2])) if len(sys.argv) > 2 else fetch()
    if os.environ.get("SAVE_DATA"):   # the daily Action saves the fetch so rich.py can draw from the same data
        with open(os.environ["SAVE_DATA"], "w", encoding="utf-8") as f:
            json.dump(data, f)
    u = data["data"]["user"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    sizes = Counter()
    for r in u["repositories"]["nodes"]:
        for e in r["languages"]["edges"]:
            sizes[LANG_NAMES.get(e["node"]["name"], e["node"]["name"])] += e["size"]
    repos = u["publicRepos"]["totalCount"]
    current, longest = streaks(days)
    os.makedirs(out, exist_ok=True)
    cards = {
        "contributions.svg": contrib_card(cal["weeks"], cal["totalContributions"]),
        "stats.svg": stats_card(cal["totalContributions"], current, longest, repos, sum(1 for d in days if d["contributionCount"])),
        "languages.svg": langs_card(sizes),
        "languages-3d.svg": langs3d_card(sizes),
        "activity.svg": activity_card(days),
        "stats-describe.svg": describe_card(glance(cal, days, repos)),
        "stats-modelcard.svg": modelcard_card(glance(cal, days, repos)),
        "stats-tensorboard.svg": tensorboard_card(glance(cal, days, repos)),
        "stats-weekday.svg": weekday_card(glance(cal, days, repos), days),
        "stats-months.svg": months_card(glance(cal, days, repos), days),
        "stats-insights.svg": insights_card(glance(cal, days, repos), days),
        "year.svg": year_card(glance(cal, days, repos), days),
        "languages-3d-wide.svg": langs3d_card(sizes, W=1000),
    }
    for name, svg in cards.items():
        with open(os.path.join(out, name), "w", encoding="utf-8") as f:
            f.write(svg)
    print("wrote", ", ".join(cards), f"| streak {current}/{longest}")


if __name__ == "__main__":
    main()
