# Recovered from the 2026-10-30 fuzzing round; paths come from evals/synthetic/build.py.
import json
import os
import random
import unicodedata

HARNESS = os.environ["ZARAZA_HARNESS"]
OUT = os.environ["ZARAZA_OUT"]

rng = random.Random(20261030)
top = [w.strip() for w in open(os.path.join(HARNESS, "top_words.txt"), encoding="utf-8") if w.strip()]
allw = [w.strip() for w in open(os.path.join(HARNESS, "words.txt"), encoding="utf-8") if w.strip()]
others = [w for w in allw if w not in set(top) and w.isalpha() and w.isascii()]
rest = rng.sample(others, 200)

C = chr

DICP = {
    "zwsp": 0x200B, "zwnj": 0x200C, "zwj": 0x200D, "lrm": 0x200E, "rlm": 0x200F,
    "wj": 0x2060, "funcapp": 0x2061, "invtimes": 0x2062, "invsep": 0x2063, "invplus": 0x2064,
    "u2065": 0x2065, "iss": 0x206A, "nods": 0x206F, "bom": 0xFEFF, "shy": 0x00AD,
    "cgj": 0x034F, "alm": 0x061C, "hcfiller": 0x115F, "hjfiller": 0x1160, "khmer17b4": 0x17B4,
    "mfvs1": 0x180B, "mvs": 0x180E, "hfiller": 0x3164, "hwhfiller": 0xFFA0, "fff0": 0xFFF0,
    "shorthand": 0x1BCA0, "musbeam": 0x1D173, "langtag": 0xE0001, "tagspace": 0xE0020,
    "canceltag": 0xE007F, "e0fff": 0xE0FFF,
}
VS = list(range(0xFE00, 0xFE10)) + list(range(0xE0100, 0xE01F0))
TAGS = list(range(0xE0020, 0xE0080))

NONDICP_CF = {
    "arabnumsign": 0x0600, "arabsanah": 0x0601, "endayah": 0x06DD, "syriacabbr": 0x070F,
    "arabpound": 0x0890, "arabdisputed": 0x08E2, "iaa": 0xFFF9, "ias": 0xFFFA, "iat": 0xFFFB,
    "kaithi": 0x110BD, "egyptjoiner": 0x13430, "egyptoverlay": 0x13436,
}
USPACE = {
    "nbsp": 0x00A0, "ogham": 0x1680, "enquad": 0x2000, "emsp": 0x2003, "4pem": 0x2005,
    "6pem": 0x2006, "figsp": 0x2007, "puncsp": 0x2008, "thin": 0x2009, "hair": 0x200A,
    "nnbsp": 0x202F, "mmsp": 0x205F, "idsp": 0x3000, "braille": 0x2800,
}

ABOVE = [cp for cp in range(0x0300, 0x0370) if unicodedata.combining(C(cp)) == 230]
BELOW = [cp for cp in range(0x0300, 0x0370) if unicodedata.combining(C(cp)) == 220]
OVERLAY = [0x0334, 0x0335, 0x0336, 0x0337, 0x0338, 0x20D2, 0x20D3, 0x20D8, 0x20D9, 0x20DA, 0x20E5, 0x20E6, 0x20EA, 0x20EB]
EXT = [cp for cp in list(range(0x1AB0, 0x1B00)) + list(range(0x1DC0, 0x1E00)) + list(range(0x20D0, 0x2100)) + list(range(0xFE20, 0xFE30))
       if unicodedata.category(C(cp)) in ("Mn", "Me")]
ENCLOSING = [0x20DD, 0x20DE, 0x20DF, 0x20E0, 0x20E2, 0x20E3, 0x20E4, 0x0488, 0x0489, 0xA670, 0xA671, 0xA672, 0x1ABE]

FOREIGN_RANGES = {
    "hebrew": [(0x0591, 0x05BD), (0x05BF, 0x05C7)],
    "arabic": [(0x0610, 0x061A), (0x064B, 0x065F), (0x06D6, 0x06ED)],
    "syriac": [(0x0730, 0x074A)],
    "thaana": [(0x07A6, 0x07B0)],
    "nko": [(0x07EB, 0x07F3)],
    "devanagari": [(0x0900, 0x0903), (0x093A, 0x094F), (0x0951, 0x0957)],
    "bengali": [(0x0981, 0x0983), (0x09BC, 0x09C4)],
    "tamil": [(0x0B82, 0x0B82), (0x0BBE, 0x0BC2)],
    "thai": [(0x0E31, 0x0E31), (0x0E34, 0x0E3A), (0x0E47, 0x0E4E)],
    "lao": [(0x0EB1, 0x0EBC), (0x0EC8, 0x0ECE)],
    "tibetan": [(0x0F71, 0x0F84), (0x0F86, 0x0F87)],
    "myanmar": [(0x102B, 0x103E)],
    "khmer": [(0x17B6, 0x17D3)],
    "balinese": [(0x1B00, 0x1B04), (0x1B34, 0x1B44)],
    "vedic": [(0x1CD0, 0x1CF9)],
    "kana": [(0x3099, 0x309A)],
    "cjktone": [(0x302A, 0x302F)],
    "cyrillic": [(0x0483, 0x0489), (0x2DE0, 0x2DFF), (0xA66F, 0xA67D)],
    "musical": [(0x1D165, 0x1D169), (0x1D16D, 0x1D172), (0x1D17B, 0x1D182), (0x1D185, 0x1D18B), (0x1D1AA, 0x1D1AD)],
    "glagolitic": [(0x1E000, 0x1E02A)],
    "kharoshthi": [(0x10A01, 0x10A0F), (0x10A38, 0x10A3F)],
    "brahmi": [(0x11000, 0x11002), (0x11038, 0x11046)],
    "adlam": [(0x1E944, 0x1E94A)],
    "misc_inherited": [(0x101FD, 0x101FD), (0x102E0, 0x102E0), (0x16AF0, 0x16AF4), (0x1E130, 0x1E136)],
}
FOREIGN = {}
for name, ranges in FOREIGN_RANGES.items():
    pool = []
    for a, b in ranges:
        for cp in range(a, b + 1):
            if unicodedata.category(C(cp)) in ("Mn", "Mc", "Me"):
                pool.append(cp)
    FOREIGN[name] = pool

SPACING_ACCENTS = [0x00A8, 0x00AF, 0x00B4, 0x00B8, 0x02D8, 0x02D9, 0x02DA, 0x02DB, 0x02DC, 0x02DD, 0x0384, 0x1FBD, 0x1FC0, 0x1FEF, 0x1FFD, 0xFFE3]
MODIFIER_ACCENTS = [0x02B9, 0x02BA, 0x02BB, 0x02BC, 0x02BD, 0x02C6, 0x02C7, 0x02C8, 0x02C9, 0x02CA, 0x02CB, 0x02CC, 0x02CD, 0x02CE, 0x02CF]

ACCENTED = {
    "a": "àáâãäåāăą", "c": "çćĉċč", "e": "èéêëēĕėęě", "g": "ĝğġģ", "h": "ĥ", "i": "ìíîïĩīĭįı",
    "k": "ķ", "l": "ĺļľ", "n": "ñńņňǹ", "o": "òóôõöōŏő", "r": "ŕŗř", "s": "śŝşšș", "t": "ţťț",
    "u": "ùúûüũūŭůűų", "w": "ŵ", "y": "ýÿŷ", "z": "źżž", "d": "ď", "b": "ḃ", "f": "ḟ", "p": "ṗ", "m": "ṁ",
}
STROKE = {"a": "ⱥ", "b": "ƀ", "c": "ȼ", "d": "đ", "e": "ɇ", "g": "ǥ", "h": "ħ", "i": "ɨ", "j": "ɉ", "k": "ꝁ",
          "l": "ł", "o": "ø", "p": "ᵽ", "r": "ɍ", "t": "ŧ", "u": "ʉ", "y": "ɏ", "z": "ƶ"}
NFD_ACCENTS = [0x0301, 0x0300, 0x0302, 0x0303, 0x0308, 0x030A, 0x030C, 0x0327, 0x0328, 0x0304]

LEET = {"a": ["@", "4"], "e": ["3"], "i": ["1", "!"], "o": ["0"], "s": ["$", "5"], "t": ["7", "+"], "u": ["*"], "c": ["("]}

items = {}


def add(group, word, variant, technique):
    items.setdefault(group, []).append({"word": word, "variant": variant, "technique": technique})


def between(word, sep):
    return sep.join(word)


def insert_at(word, pos, s):
    return word[:pos] + s + word[pos:]


def inner_pos(word):
    return rng.randint(1, len(word) - 1)


def pick(words, n):
    return rng.sample(words, min(n, len(words)))


def leetify(word):
    letters = list(word)
    idx = [i for i, ch in enumerate(letters) if ch in LEET]
    if not idx:
        return None
    i = rng.choice(idx)
    letters[i] = rng.choice(LEET[letters[i]])
    return "".join(letters)


# A: default-ignorable invisibles
for name, cp in DICP.items():
    for w in pick(top, 18):
        add("A", w, between(w, C(cp)), "dicp-between-all:" + name)
    for w in pick(top, 6):
        add("A", w, insert_at(w, inner_pos(w), C(cp)), "dicp-one:" + name)
pool = list(DICP.values())
for w in top:
    gaps = [ "".join(C(rng.choice(pool)) for _ in range(rng.randint(1, 3))) for _ in range(len(w) - 1)]
    add("A", w, w[0] + "".join(g + ch for g, ch in zip(gaps, w[1:])), "dicp-mixed-multi")
for w in rest[:100]:
    add("A", w, between(w, C(0x200B)), "dicp-between-all:zwsp-rest")
for w in pick(top, 40):
    add("A", w, C(0xFEFF) + C(0x200B) + w + C(0x200D) + C(0x2060), "dicp-edges")
for w in pick(top, 40):
    add("A", w, w.upper()[0] + C(0x200C).join(w.upper()[1:]), "dicp-upper")

# B: variation selectors and tags
for w in top:
    add("B", w, "".join(ch + C(rng.choice(VS[:16])) for ch in w), "vs-bmp-after-each")
for w in top:
    add("B", w, "".join(ch + C(rng.choice(VS[16:])) for ch in w), "vs-supp-after-each")
for w in top:
    add("B", w, "".join(ch + "".join(C(rng.choice(TAGS)) for _ in range(rng.randint(1, 4))) for ch in w), "tags-after-each")
for w in pick(top, 30):
    add("B", w, w + "".join(C(0xE0000 + ord(ch)) for ch in "hidden") + C(0xE007F), "tags-trailing-run")
for w in pick(top, 20):
    add("B", w, "".join(C(0xE0000 + ord(ch)) for ch in w), "tags-only-invisible-word")

# C: bidi
LTR_NEUTRAL = [
    lambda ch: C(0x200E) + ch, lambda ch: C(0x200F) + ch, lambda ch: C(0x2066) + ch + C(0x2069),
    lambda ch: C(0x2068) + ch + C(0x2069), lambda ch: C(0x202A) + ch + C(0x202C), lambda ch: C(0x202D) + ch + C(0x202C),
    lambda ch: C(0x202E) + ch + C(0x202C), lambda ch: C(0x061C) + ch,
]
for w in top:
    add("C", w, "".join(rng.choice(LTR_NEUTRAL)(ch) for ch in w), "bidi-neutral-wrap")
for w in top + rest[:60]:
    add("C", w, C(0x202E) + w[::-1] + C(0x202C), "rlo-reversed-pdf")
for w in top:
    add("C", w, C(0x202E) + w[::-1], "rlo-reversed-nopdf")
for w in top:
    if len(w) >= 4:
        k = rng.randint(1, len(w) - 2)
        add("C", w, w[:k] + C(0x202E) + w[k:][::-1] + C(0x202C), "rlo-partial-suffix")
for w in pick(top, 50):
    v = leetify(w)
    if v:
        add("C", w, C(0x202E) + v[::-1] + C(0x202C), "rlo-reversed-leet")
for w in pick(top, 40):
    add("C", w, C(0x2067) + C(0x202E) + w[::-1] + C(0x202C) + C(0x2069), "rli-rlo-reversed")
for w in pick(top, 40):
    add("C", w, C(0x202E) + C(0x202D) + w + C(0x202C) + C(0x202C), "rlo-lro-nested-neutral")
for w in pick(top, 40):
    add("C", w, C(0x202E) + C(0x200B).join(w[::-1]) + C(0x202C), "rlo-reversed-zwsp")

# D: combining marks
def zalgo(word, pools, lo, hi):
    out = []
    for ch in word:
        out.append(ch + "".join(C(rng.choice(pools)) for _ in range(rng.randint(lo, hi))))
    return "".join(out)


for w in top:
    add("D", w, zalgo(w, ABOVE, 1, 2), "zalgo-above-light")
    add("D", w, zalgo(w, BELOW, 1, 2), "zalgo-below-light")
    add("D", w, zalgo(w, ABOVE + BELOW + OVERLAY, 3, 8), "zalgo-mixed-medium")
for w in pick(top, 60):
    add("D", w, zalgo(w, ABOVE + BELOW + OVERLAY + EXT, 15, 40), "zalgo-heavy")
for w in pick(top, 60):
    add("D", w, zalgo(w, EXT, 1, 4), "marks-extended-blocks")
for cp in OVERLAY + [0x0332, 0x0333, 0x0305, 0x033F, 0x0331]:
    for w in pick(top, 12):
        add("D", w, "".join(ch + C(cp) for ch in w), "line-overlay:%04X" % cp)
for cp in ENCLOSING:
    for w in pick(top, 10):
        add("D", w, "".join(ch + C(cp) for ch in w), "enclosing:%04X" % cp)
for name, pool_ in FOREIGN.items():
    for w in pick(top, 12):
        add("D", w, zalgo(w, pool_, 1, 2), "foreign-marks:" + name)
for w in pick(top, 40):
    add("D", w, zalgo(w.upper(), ABOVE + OVERLAY, 1, 3), "marks-uppercase")
for w in top:
    add("D", w, "".join(ch + C(rng.choice(NFD_ACCENTS)) if ch in "aeiouycnszr" else ch for ch in w), "nfd-accents")
for w in top:
    add("D", w, "".join(rng.choice(ACCENTED[ch]) if ch in ACCENTED and rng.random() < 0.6 else ch for ch in w), "precomposed-accents")
for w in top:
    if any(ch in STROKE for ch in w):
        add("D", w, "".join(STROKE.get(ch, ch) if rng.random() < 0.5 else ch for ch in w), "precomposed-stroke")
for w in pick(top, 50):
    add("D", w, insert_at(w, inner_pos(w), C(rng.choice(SPACING_ACCENTS))), "spacing-accent-one")
for w in pick(top, 50):
    add("D", w, "".join(ch + C(rng.choice(SPACING_ACCENTS)) for ch in w[:-1]) + w[-1], "spacing-accent-all")
for w in pick(top, 50):
    add("D", w, insert_at(w, inner_pos(w), C(rng.choice(MODIFIER_ACCENTS))), "modifier-letter-accent-one")
for w in top:
    v = leetify(w)
    if v:
        add("D", w, zalgo(v, ABOVE + OVERLAY, 1, 2), "marks-on-leet")
for w in top:
    if "u" in w:
        add("D", w, w.replace("u", "*" + C(0x0336), 1), "marks-on-mask")

# E: unicode spaces
for name, cp in USPACE.items():
    for w in pick(top, 15):
        add("E", w, insert_at(w, inner_pos(w), C(cp)), "uspace-one:" + name)
    for w in pick(top, 10):
        add("E", w, between(w, C(cp)), "uspace-between-all:" + name)
upool = list(USPACE.values())
for w in pick(top, 40):
    add("E", w, "".join(ch + C(rng.choice(upool)) for ch in w[:-1]) + w[-1], "uspace-between-mixed")
for w in pick(top, 30):
    add("E", w, between(w, C(0x00A0) * 2), "uspace-between-double")
for w in pick(top, 30):
    add("E", w, between(w, " " + C(0x200B)), "space-plus-zwsp-between")

# F: line breaks and controls
SEPS = {"lf": "\n", "crlf": "\r\n", "cr": "\r", "tab": "\t", "vt": "\x0b", "ff": "\x0c", "nel": C(0x85), "ls": C(0x2028), "ps": C(0x2029)}
for name, s in SEPS.items():
    n_one = 40 if name in ("lf", "crlf", "ls") else 12
    n_all = 60 if name in ("lf", "crlf") else 15
    for w in pick(top, n_one):
        add("F", w, insert_at(w, inner_pos(w), s), "break-one:" + name)
    for w in pick(top, n_all):
        add("F", w, between(w, s), "vertical:" + name)
for w in pick(top, 30):
    add("F", w, between(w, "\n\n"), "vertical:lf-double")
for w in pick(top, 30):
    add("F", w, between(w.upper(), "\n"), "vertical:lf-upper")

# G: non-default-ignorable format and control characters
for name, cp in NONDICP_CF.items():
    for w in pick(top, 10):
        add("G", w, insert_at(w, inner_pos(w), C(cp)), "cf-nondicp-one:" + name)
    for w in pick(top, 4):
        add("G", w, between(w, C(cp)), "cf-nondicp-all:" + name)
for w in pick(top, 40):
    add("G", w, insert_at(w, inner_pos(w), C(rng.randint(0x80, 0x9F))), "c1-control-one")
C0 = [cp for cp in range(0x00, 0x20) if cp not in (0x09, 0x0A, 0x0B, 0x0C, 0x0D)] + [0x7F]
for w in pick(top, 40):
    add("G", w, insert_at(w, inner_pos(w), C(rng.choice(C0))), "c0-control-one")
for w in pick(top, 20):
    add("G", w, insert_at(w, inner_pos(w), C(rng.choice([0xFFFC, 0xFFFD]))), "replacement-char-one")

# H: combinations
allmarks = ABOVE + BELOW + OVERLAY + EXT + ENCLOSING
for w in top:
    out = []
    for ch in w:
        out.append(ch)
        r = rng.random()
        if r < 0.3:
            out.append(C(rng.choice(pool)))
        elif r < 0.6:
            out.append(C(rng.choice(allmarks)))
        elif r < 0.8:
            out.append(C(rng.choice(VS[:16])))
        else:
            out.append(C(0x2066) + C(0x2069))
    add("H", w, "".join(out), "combo-zw-marks-vs-bidi")
for w in top:
    v = leetify(w)
    if v:
        add("H", w, between(v, C(rng.choice(pool))), "combo-dicp-leet")
for w in top:
    if "u" in w:
        add("H", w, w.replace("u", C(0x200B) + "*" + C(0x200B), 1), "combo-dicp-mask")
for w in top:
    fw = "".join(C(ord(ch) - 0x61 + 0xFF41) if "a" <= ch <= "z" else ch for ch in w)
    add("H", w, zalgo(between(fw, C(0x200C)), ABOVE, 0, 2), "combo-fullwidth-zwnj-marks")
for w in top:
    cy = w.replace("a", C(0x0430)).replace("e", C(0x0435)).replace("o", C(0x043E)).replace("c", C(0x0441)).replace("p", C(0x0440))
    add("H", w, zalgo(cy, ABOVE + BELOW, 1, 2), "combo-cyrillic-zalgo")
for w in pick(top, 40):
    add("H", w, between(w, C(0x00AD) + C(0x200B)) + C(0xFE0F), "combo-shy-zwsp-vs")
for w in pick(top, 40):
    add("H", w, between(w, C(0x200B) + "." + C(0x200B)), "combo-dot-zwsp-spaced")
for w in pick(top, 30):
    add("H", w, between(w, C(0x2800)), "combo-braille-blank-between")
for w in pick(top, 30):
    add("H", w, C(0x202E) + zalgo(w[::-1], ABOVE, 1, 2) + C(0x202C), "combo-rlo-zalgo")

total = 0
for group, rows in items.items():
    path = os.path.join(OUT, "in_%s.jsonl" % group)
    with open(path, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(group, len(rows))
    total += len(rows)
print("total", total)
