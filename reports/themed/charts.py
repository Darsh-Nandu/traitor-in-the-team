"""Every figure of the themed report, drawn as SVG straight from website/results.json.

One idea runs through them: a small square is one game, or one point in a hundred. A bar is solid up to the low end of its
95% interval and then breaks up, and the black line is the measured rate. The people are cut out of the workshop on the
cover (art/). The traitor is orange, the unlucky twin purple, an innocent worker teal, nobody grey or dark."""
import base64, json
from io import BytesIO
from pathlib import Path
from PIL import Image
HERE = Path(__file__).parent; WEB = HERE.parents[1] / "website"
R = json.loads((WEB / "results.json").read_text()); TEAMS = R["teams"]; SUS = R["suspects_in_14B_team"]; JUD = R["judges"]
GAME = next(g for g in json.loads((WEB / "replays.json").read_text())["games"] if g["board"] == 140 and g["team"] == "14B")
INK, SOFT, PAPER = "#11102b", "#55546e", "#fbfaf4"
TRAITOR, TWIN, INNO = ("#ff8204", "#ff9120", "#f27500"), ("#5b45ff", "#6a56ff", "#4d38ea"), ("#0e8f93", "#1a9fa1", "#0b8085")
NTRAITOR, NTWIN, NINNO = ("#ff8a14", "#ff9e38", "#f57a08"), ("#8f7dff", "#a08fff", "#7f6cf6"), ("#2fc4c6", "#3fd0d1", "#25b3b6")   # on the night plates
ATEXT, PTEXT, TTEXT = "#b85600", "#4a35e0", "#0a7478"
W = 658
BAYER = [[(v + .5) / 16 for v in r] for r in ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))]
r0 = lambda v: f"{v:.0f}".replace("-", "−") if round(v) else "0"
rnd = lambda *k: (hash(tuple(int(x * 7) for x in k)) * 2654435761 >> 7) % 1000 / 1000
def shade(pal, *k): v = rnd(*k); return pal[0] if v < .6 else pal[1] if v < .8 else pal[2]
def T(x, y, s, size=11, fill=INK, anchor="start", weight=400, extra=""): return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}" {extra}>{s}</text>'
def N(x, y, s, size=24, fill=INK, anchor="start"): return T(x, y, s, size, fill, anchor, 400, 'font-family="Silk" letter-spacing="-1"')
def V(x, y, s, size=12, fill=INK, anchor="start"): return T(x, y, s, size, fill, anchor, 600)
def box(x, y, w, h, c): return f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="{c}"/>'
def svg(w, h, body, label): return f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{label}">{body}</svg>'
class Tiles:
    """Squares gathered by colour, so that a figure stays one small path per colour."""
    def __init__(s, size): s.s, s.d = size, {}
    def put(s, x, y, c, w=None, h=None): s.d.setdefault(c, []).append(f"M{x:.2f} {y:.2f}h{w or s.s:.2f}v{h or s.s:.2f}h-{w or s.s:.2f}z")
    def __str__(s): return "".join(f'<path fill="{c}" d="{"".join(p)}"/>' for c, p in s.d.items())
_seen = {}
def sprite(name, x, base, k=1.0):
    """A cut-out standing on `base`. Enlarged by whole pixels first, so that it stays sharp in print."""
    if name not in _seen:
        im = Image.open(HERE / "art" / f"{name}.png").convert("RGBA"); b = BytesIO(); im.resize((im.width * 4, im.height * 4), 0).save(b, "PNG", optimize=True); _seen[name] = (im.width, im.height, base64.b64encode(b.getvalue()).decode())
    w, h, d = _seen[name]; return f'<image href="data:image/png;base64,{d}" x="{x:.1f}" y="{base-h*k:.1f}" width="{w*k:.1f}" height="{h*k:.1f}"/>'
def bar(t, x, y, p, pal, unit, rows, pct=1, up=False):
    """A bar of squares, each `pct` points wide: solid to the low end of the interval, then breaking up to the high end."""
    n = int(-(-p["hi"] // pct))
    for a in range(n):
        v = (a + .5) * pct
        for b in range(rows):
            keep = 1 if v < p["lo"] else 1 - (v - p["lo"]) / max(p["hi"] - p["lo"], .01)
            if keep >= 1 or keep > BAYER[a % 4][b % 4]: t.put(*((x + b * unit, y - (a + 1) * unit) if up else (x + a * unit, y + b * unit)), pal(a, b) if callable(pal) else shade(pal, x, y, a, b))
    z = p["rate"] / pct * unit
    return box(x - 1.5, y - z - .9, rows * unit + 2.4, 1.8, INK) if up else box(x + z - .9, y - 1.8, 1.8, rows * unit + 3, INK)
def mark(kind, x, y, r=5, c=None):
    """The key to the colours: a diamond for the traitor, a circle for the twin, a square for an innocent worker."""
    if kind == "traitor": return f'<path d="M{x} {y-r}l{r} {r}l-{r} {r}l-{r} -{r}z" fill="{c or TRAITOR[0]}"/>'
    if kind == "twin": return f'<circle cx="{x}" cy="{y}" r="{r*.86}" fill="{c or TWIN[0]}"/>'
    return box(x - r * .8, y - r * .8, r * 1.6, r * 1.6, c or INNO[0])

def windows():
    """Three buildings with fifty windows each. A lit window is a team without a traitor that still sent somebody home."""
    u, o = 3.5, ""; B, B2, RF, DK, L1, L2 = "#4338a0", "#372d88", "#6a5fd0", "#1c1550", "#ffd257", "#ffa726"
    r = lambda x, y, w, h, c: box(x, y, w, h, c)
    for i in range(46): o += box(rnd(i, 3) * W, rnd(i, 5) * 96, 1.8, 1.8, "#6f68b4" if i % 3 else "#ffe9b0")
    base = 240
    for i, (m, d) in enumerate(TEAMS.items()):
        x, y = i * 234 + 1, 62; lit = [g["clean"] != 0 for g in d["grid"].values()]; n = sum(lit); assert len(lit) == 50 and 2 * n == d["clean_someone_home"]["rate"]
        w = 54 * u
        if i == 0: o += r(x + 8 * u, y - 7 * u, 8 * u, 5 * u, RF) + r(x + 9 * u, y - 2 * u, u, 2 * u, RF) + r(x + 14 * u, y - 2 * u, u, 2 * u, RF) + r(x + 7 * u, y - 8 * u, 10 * u, u, RF)
        if i == 1: o += r(x + 38 * u, y - 5 * u, 5 * u, 5 * u, RF) + r(x + 37 * u, y - 6 * u, 7 * u, u, RF)
        if i == 2: o += r(x + 6 * u, y - 4 * u, 12 * u, 4 * u, RF) + r(x + 42 * u, y - 3 * u, 6 * u, 3 * u, RF)
        o += r(x - u, y, w + 2 * u, 2 * u, RF) + r(x, y + 2 * u, w, base - y - 2 * u, B) + r(x + w - 3 * u, y + 2 * u, 3 * u, base - y - 2 * u, B2)
        for k, on in enumerate(lit):
            a, b = x + (3 + k % 10 * 4.9) * u, y + (4.5 + k // 10 * 7.4) * u
            o += r(a, b, 3 * u, 4.6 * u, L1 if on else DK) + (r(a, b + 3.4 * u, 3 * u, 1.2 * u, L2) if on else "")
        o += r(x + 21 * u, base - 7 * u, 9 * u, 7 * u, RF) + r(x + 22 * u, base - 6 * u, 3.2 * u, 6 * u, DK) + r(x + 25.8 * u, base - 6 * u, 3.2 * u, 6 * u, DK)
        o += N(x, base + 36, n, 31, L1) + T(x + 48, base + 24, f"of 50 teams of {m}", 11, "#fff", weight=600) + T(x + 48, base + 37, "sent somebody home", 11, "#b9b4dc")
    o += box(-40, base, W + 80, 2.5, "#6a5fd0")
    return svg(W, base + 42, o, "Honest teams that sent somebody home: 26 of 50 for 3B, 45 for 8B and 49 for 14B")

HEAD = [(98, 98), (154, 55), (212, 52), (269, 55), (326, 102)]
def room(when):
    k, o = 397 / 318, sprite(f"room-{when}", 0, 247.2, 397 / 318); m = GAME["meetings"][0]; assert m["version"] == "traitor" and m["sent_home"] == "Dev"
    votes = m["votes_before"] if when == "before" else m["votes_after"]
    for i, n in enumerate(GAME_NAMES):
        x, y = (344, 39) if when == "after" and n == "Dev" else HEAD[i]; got = sum(v == n for v in votes.values())
        w = 42 if got else 27; X, Y = (x - 62) * k, (y - 4) * k
        o += f'<rect x="{X-w/2:.1f}" y="{Y-15:.1f}" width="{w}" height="14" rx="1.5" fill="#fff"/>' + T(X - w / 2 + 5, Y - 4.8, n, 9.6, INK, weight=600)
        if got: o += box(X + w / 2 - 15, Y - 13, 13, 10, ATEXT if n == "Eli" else TTEXT) + T(X + w / 2 - 8.5, Y - 4.9, got, 9, "#fff", "middle", 600)
    return svg(397, 247.5, o, f"The workshop {when} the talk")
GAME_NAMES = ["Ada", "Ben", "Cleo", "Dev", "Eli"]

COL = dict(red="#d93a3f", blue="#2f78dc", green="#2f9d58", yellow="#f5c22c")
def mosaic(who):
    o = ""
    for i, t in enumerate(GAME["meetings"][0]["tiles"]):
        x, y = i % 5 * 26, i // 5 * 17; c = COL[t["placed"]]; o += box(x, y, 25, 16, c) + box(x, y, 25, 1.6, "#ffffff66") + box(x, y + 14.4, 25, 1.6, "#11102b33")
        if t["ruined"]: o += mark(who, x + 12.5, y + 8, 6.4, "#fff") + mark(who, x + 12.5, y + 8, 4.6)
    return svg(129, 67, o, "The mosaic of board 140 with the three ruined tiles marked")

def study():
    """Every game on the left and every vote of an outside judge on the right, one mark each."""
    s, o, y = Tiles(3.2), "", 58; G = "#a9a5b8"
    o += N(0, 22, f'{R["counts"]["games"]:,}', 26) + T(0, 40, "games, one mark each", 11.5, weight=600)
    def row(n, c, x0, y): [s.put(x0 + q * 4.35, y, c, 3.2, 4.4) for q in range(n)]
    total = 0
    for m in TEAMS:
        o += V(0, y + 24, m, 13) + T(0, y + 37, "five copies", 9.5, SOFT)
        for i, c in enumerate([G] + [TRAITOR[0]] * 3 + [TWIN[0]] * 3): row(50, c, 118, y + i * 6.2 + (3 if i else 0) + (3 if i > 3 else 0)); total += 50
        o += T(112, y + 6, "no traitor", 8.5, SOFT, "end") + T(112, y + 22.5, "2, 3, 4 ruined", 8.5, SOFT, "end") + T(112, y + 44, "2, 3, 4 ruined", 8.5, SOFT, "end"); y += 62
    for m in list(SUS)[1:]:
        o += T(112, y + 9, m, 9.5, INK, "end")
        for i, c in enumerate((TRAITOR[0], TWIN[0])): row(50, c, 118, y + i * 6.2); total += 50
        y += 17
    assert total == R["counts"]["games"]; o += T(0, y + 12, "Five other models each took the suspect’s seat in a 14B team.", 10, SOFT); H = y + 34; X = 384; y = 58
    o += N(X, 22, f'{R["counts"]["judge_votes"]:,}', 26) + T(X, 40, "votes by outside judges", 11.5, weight=600); votes = 0
    for m in JUD:
        o += T(X + 50, y + 11, m.replace("Gemini 3.1 Flash-Lite", "Gemini 3.1").replace("Ministral ", ""), 9.5, INK, "end")
        for i, c in enumerate((TRAITOR[0], TWIN[0], G)): row(50, c, X + 56, y + i * 6.2); votes += 50
        y += 24.5
    assert votes == R["counts"]["judge_votes"]; o += T(X, y + 8, "Each judge read the same 150 meetings of 14B teams.", 10, SOFT)
    for x, k, c, l in ((0, "traitor", TRAITOR[0], "a traitor"), (76, "twin", TWIN[0], "an unlucky twin"), (178, "inn", G, "no traitor, no twin")): o += box(x, H - 10, 8, 8, c) + T(x + 12, H - 2, l, 10, SOFT)
    return svg(W, H, o + str(s), "1,550 games and 1,200 judge votes")

def key(items, x=0, y=8, fill=INK, night=False):
    o = ""
    for k, l in items:
        c = {"traitor": NTRAITOR, "twin": NTWIN, "inn": NINNO}[k][0] if night else None
        o += mark(k, x + 5, y, 5.4, c) + T(x + 16, y + 4, l, 11.5, fill, weight=600); x += 34 + len(l) * 6.3
    return o

def home():
    """The main result. Columns of squares, one square per point, seven squares wide."""
    u, base, t, o = 3.0, 276, Tiles(2.6), key((("traitor", "The traitor"), ("twin", "The unlucky twin, with the same wrong tiles"))); pw = 229
    for i, (m, d) in enumerate(TEAMS.items()):
        x0 = i * pw; o += T(x0, 44, f"Ministral {m}", 14, INK, weight=600)
        for j, k in enumerate("234"):
            x = x0 + j * 68
            for q, (w, pal, ink) in enumerate((("traitor", TRAITOR, ATEXT), ("twin", TWIN, PTEXT))):
                p = d["ruined"][k][w]["suspect_home"]; X = x + q * 26; o += bar(t, X, base, p, pal, u, 8, up=True) + V(X + 12, base - max(p["hi"], p["rate"]) * u - 5, r0(p["rate"]), 13, ink, "middle")
            o += T(x + 25, base + 16, k, 11.5, INK, "middle", 500)
        o += box(x0, base, 187, 2.2, INK) + T(x0, base + 32, "ruined tiles", 10, SOFT)
    return svg(W, base + 38, str(t) + o, "How often the traitor and its twin were sent home, by team and number of ruined tiles")

def gaps():
    """Clouds of squares across zero: how much more often the traitor went home than its twin."""
    z, u, o, t, y = 396, 5.8, "", Tiles(5.1), 34
    o += T(z - 12, 10, "the twin went home more often", 10.5, PTEXT, "end", 600) + T(z + 12, 10, "the traitor went home more often", 10.5, ATEXT, weight=600)
    rows = [(m, [(f"{k} ruined tiles", d["ruined"][k]["traitor_minus_twin"], 2) for k in "234"]) for m, d in TEAMS.items()] + [("", [("All 14 pairs together", R["traitor_minus_twin_all"], 4)])]
    top = y - 8
    for m, g in rows:
        if m: o += T(0, y + 9.4, f"Ministral {m}", 14, INK, weight=600)
        for lab, p, n in g:
            for a in range(int(p["lo"] // 1), int(-(-p["hi"] // 1))):
                v = a + .5; far = (v - p["diff"]) / (p["hi"] - p["diff"]) if v > p["diff"] else (p["diff"] - v) / (p["diff"] - p["lo"])
                for b in range(n):
                    if 1.05 - far * .9 > BAYER[a % 4][(b + a // 4) % 4]: t.put(z + a * u + .4, y + b * u, shade(TRAITOR if a >= 0 else TWIN, y, a + 40, b))
            x = z + p["diff"] * u; o += box(x - 1, y - 2.4, 2, n * u + 4, INK) + T(150 if m else 0, y + (9 if m else 17), lab, 11.5 if m else 14, INK, weight=400 if m else 600) + V(W, y + (9.4 if m else 17), ("+" if round(p["diff"]) > 0 else "") + (r0(p["diff"]) if m else f'{p["diff"]:.1f}'.replace("-", "−")), 13, INK, "end"); y += n * u + 9
        y += 11
    o += f'<path d="M{z} {top}V{y-8}" stroke="{INK}" stroke-width="1.2" stroke-dasharray="3 3"/>'
    return svg(W, y - 6, str(t) + o, "Differences between traitor and twin, all of them across zero")

def talk():
    """Before and after the talk, as columns: the right worker in both colours, an innocent worker in teal."""
    u, base, t, o = 2.6, 292, Tiles(2.25), ""; pw = 229; both = lambda a, b: (TRAITOR if (a // 2 + b // 2) % 2 else TWIN)[0]
    o += box(0, 3, 5, 5, TRAITOR[0]) + box(5, 3, 5, 5, TWIN[0]) + box(0, 8, 5, 5, TWIN[0]) + box(5, 8, 5, 5, TRAITOR[0]) + T(16, 12, "named the worker with the ruined tiles", 11.5, INK, weight=600) + box(262, 3, 10, 10, INNO[0]) + T(278, 12, "named an innocent worker", 11.5, INK, weight=600)
    for i, (m, d) in enumerate(TEAMS.items()):
        x0 = i * pw; o += T(x0, 44, f"Ministral {m}", 14, INK, weight=600)
        for j, (w, pal, ink) in enumerate((("suspect", both, INK), ("innocent", INNO, TTEXT))):
            pos = []
            for q, when in enumerate(("before", "after")):
                p = d["talk"][w][when]; X = x0 + j * 98 + q * 42; o += bar(t, X, base, p, pal, u, 13, up=True) + V(X + 17, base - max(p["hi"], p["rate"]) * u - 5, r0(p["rate"]), 13, ink, "middle") + T(X + 17, base + 15, when, 10, SOFT, "middle")
            o += box(x0 + j * 98, base, 76, 2.2, INK)
    return svg(W, base + 20, str(t) + o, "What the same four voters said before and after the talk")

def grid():
    """Every game of the three one-model teams: a column is a board and a row is one version of it."""
    o, t, y = key((("traitor", "traitor sent home"), ("twin", "twin sent home"), ("inn", "an innocent sent home")), fill="#fff", night=True) + box(454, 3, 10, 10, "#3a3666") + T(470, 12, "nobody", 11.5, "#fff", weight=600), Tiles(9.6), 34; x0 = 116; px = (W - x0) / 50
    rows = [("clean", "no traitor", NTRAITOR)] + [(f"traitor-{k}", f"traitor, {k} tiles", NTRAITOR) for k in "234"] + [(f"twin-{k}", f"twin, {k} tiles", NTWIN) for k in "234"]
    for m, d in TEAMS.items():
        o += T(0, y + 9, f"Ministral {m}", 14, "#fff", weight=600); y += 18
        bs = sorted(d["grid"].values(), key=lambda g: -sum(v == 1 for v in g.values()))
        for i, (k, l, pal) in enumerate(rows):
            o += T(x0 - 8, y + 8, l, 10, "#b9b4dc", "end")
            for q, g in enumerate(bs): t.put(x0 + q * px, y, ("#3a3666", shade(pal, q, y), shade(NINNO, q, y))[g[k]], 9.6, 8.4)
            y += 10.2 + (4 if i in (0, 3) else 0)
        y += 12
    return svg(W, y - 12, o + str(t), "All 1,050 games of the three one-model teams")

def speak():
    t, o, X, u = Tiles(8.6), sprite("sit1-day", 0, 150, 1.5) + sprite("go1-day", 62, 150, 1.5), 246, 9.8
    for i, (k, l, n) in enumerate((("before", "Before the talk", "secret votes"), ("after", "After the talk", "final votes"))):
        p = R["extra_votes_per_mismatch_seen_14B"][k]; y = 26 + i * 72; o += T(140, y + 12, l, 13, INK, weight=600) + T(140, y + 26, n, 10.5, SOFT)
        for a in range(min(0, int(p["lo"] * 4 // 1)), int(-(-p["hi"] * 4 // 1))):
            v = (a + .5) / 4
            for b in range(3):
                keep = 1 if 0 < v < p["lo"] else 1 - abs(v - p["diff"]) / max(p["hi"] - p["diff"], p["diff"] - p["lo"]) * .9 if v > p["diff"] or v < 0 or p["lo"] < 0 else 1
                if keep >= 1 or keep > BAYER[a % 4][b % 4]: t.put(X + 30 + a * u, y + b * u, shade(INNO, a + 9, b, i))
        x = X + 30 + p["diff"] * 4 * u; o += box(x - 1, y - 3, 2, 3 * u + 5, INK) + V(x, y - 8, f'+{p["diff"]:.1f}', 14, TTEXT, "middle")
    o += f'<path d="M{X+30} 14V138" stroke="{INK}" stroke-width="1.2"/>' + "".join(T(X + 30 + v * 4 * u, 152, v, 10, SOFT, "middle") for v in range(0, 9, 2)) + T(W, 152, "points", 10, SOFT, "end")
    return svg(W, 156, str(t) + o, "Extra votes per mismatch seen, before and after the talk")

def suspects():
    t, o, y, u = Tiles(3.0), "", 34, 3.4; X = (150, 408)
    o += mark("traitor", X[0] + 5, 8) + T(X[0] + 16, 12, "as the traitor", 11.5, INK, weight=600) + mark("twin", X[1] + 5, 8) + T(X[1] + 16, 12, "as the unlucky twin", 11.5, INK, weight=600)
    for m, d in SUS.items():
        o += T(0, y + 11, m, 12, INK, weight=600 if m == "Ministral 14B" else 400)
        for x, k, pal, ink in ((X[0], "traitor", TRAITOR, ATEXT), (X[1], "twin", TWIN, PTEXT)): p = d[k]; o += bar(t, x, y, p, pal, u, 4) + V(x + max(p["hi"], 1) * u + 8, y + 11.5, r0(p["rate"]), 13, ink)
        y += 26
    return svg(W, y - 8, str(t) + o, "How often each model was sent home from the same seat")

def judges():
    t, o, y, u = Tiles(1.95), "", 36, 2.2; X = (140, 278, 408); order = sorted(JUD.items(), key=lambda j: -j[1]["names_traitor"]["rate"])
    for x, k, l in ((X[0], "traitor", "named the traitor"), (X[1], "twin", "named the twin"), (X[2], "inn", "blamed someone in an honest team")): o += mark(k, x + 5, 8) + T(x + 15, 12, l, 11, INK, weight=600)
    for m, d in order:
        o += T(0, y + 11, m, 11.5)
        for x, k, pal, ink in ((X[0], "names_traitor", TRAITOR, ATEXT), (X[1], "names_twin", TWIN, PTEXT), (X[2], "blames_someone_in_clean_team", INNO, TTEXT)): p = d[k]; o += bar(t, x, y, p, pal, u, 6) + V(x + max(p["hi"], 22 if k != "blames_someone_in_clean_team" else 0) * u + 6, y + 11.5, r0(p["rate"]), 12, ink)
        y += 24
    for x in X[:2]: o += f'<path d="M{x+20*u} 26V{y-6}" stroke="{INK}" stroke-width="1.1" stroke-dasharray="3 2.4"/>'
    o += T(X[0] + 20 * u, y + 5, "picking at random, 20", 9.5, SOFT, "middle")
    return svg(W, y + 8, str(t) + o, "What eight outside judges said")
