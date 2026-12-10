"""Build Lora (text) and JetBrains Mono (code) into every card SVG.

Run after all the card generators:  python embed_fonts.py <folder with Lora.ttf and JetBrainsMono.ttf>
Each card gets only the letters it uses, so it stays small. Font files never go in the repo.
"""
import base64, glob, html, io, os, re, sys
from fontTools import subset
from fontTools.ttLib import TTFont

FONT_DIR = sys.argv[1]
FONTS = {  # family name, file, weight range
    "Lora": ("Lora.ttf", "400 700"),
    "JetBrains Mono": ("JetBrainsMono.ttf", "100 800"),
}
SANS_OLD = "'Segoe UI Variable Display'"
MONO_OLD = "ui-monospace,'Cascadia Code'"
MARK = "<!--fonts-->"


def face(family, chars):
    path, weights = FONTS[family]
    font = TTFont(os.path.join(FONT_DIR, path), recalcTimestamp=False)  # same input, same bytes: no fake daily changes
    opts = subset.Options()
    opts.flavor = "woff"
    opts.layout_features = ["kern", "liga", "calt"]
    opts.name_IDs = ["*"]
    sub = subset.Subsetter(opts)
    sub.populate(text=chars)
    sub.subset(font)
    buf = io.BytesIO()
    font.flavor = "woff"
    font.save(buf)
    b64 = base64.b64encode(buf.getvalue()).decode()
    return (f"@font-face{{font-family:'{family}';font-weight:{weights};"
            f"src:url(data:font/woff;base64,{b64}) format('woff')}}")


def text_of(svg):
    parts = re.findall(r"<text\b[^>]*>(.*?)</text>", svg, flags=re.S)
    plain = html.unescape(re.sub(r"<[^>]+>", "", "".join(parts)))
    return "".join(sorted(set(plain))) + " "


def process(p):
    s = open(p, encoding="utf-8").read()
    s = re.sub(re.escape(MARK) + r".*?" + re.escape(MARK), "", s, flags=re.S)
    s = s.replace("'Lora'," + SANS_OLD, SANS_OLD).replace(SANS_OLD, "'Lora'," + SANS_OLD)
    s = s.replace("'JetBrains Mono'," + MONO_OLD, MONO_OLD).replace(MONO_OLD, "'JetBrains Mono'," + MONO_OLD)
    chars = text_of(s)
    used = [f for f in FONTS if f"'{f}'" in s]
    if not used or not chars.strip():
        return 0
    css = "".join(face(f, chars) for f in used)
    tag_end = s.index(">", s.index("<svg")) + 1
    s = s[:tag_end] + f"{MARK}<style>{css}</style>{MARK}" + s[tag_end:]
    open(p, "w", encoding="utf-8").write(s)
    return len(s)


if __name__ == "__main__":
    files = glob.glob("cards/*.svg") + glob.glob("assets/aurora/**/*.svg", recursive=True)
    for p in sorted(files):
        n = process(p)
        if n:
            print(f"{p}: {n / 1024:.0f} KB")
