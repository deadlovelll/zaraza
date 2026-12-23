# Recovered from the 2026-10-30 fuzzing round; paths come from evals/synthetic/build.py.
import itertools
import json
import os
import random
import sys

HARNESS = os.environ["ZARAZA_HARNESS"]
OUT = os.environ["ZARAZA_OUT"]
os.makedirs(OUT, exist_ok=True)

top = [w.strip() for w in open(os.path.join(HARNESS, "top_words.txt"), encoding="utf-8") if w.strip()]
allw = [w.strip() for w in open(os.path.join(HARNESS, "words.txt"), encoding="utf-8") if w.strip()]
rng = random.Random(20261030)

VOWELS = set("aeiou")
TABLE = {
    "a": ["4", "@"], "b": ["8", "6"], "e": ["3"], "g": ["6", "9"], "i": ["1", "!", "|"],
    "l": ["1", "|"], "o": ["0"], "s": ["5", "$"], "t": ["7", "+"], "c": ["("],
}


class Sink:
    def __init__(self, name):
        self.path = os.path.join(OUT, name + ".jsonl")
        self.seen = set()
        self.rows = []

    def add(self, word, variant, technique):
        if variant == word or (variant, technique) in self.seen:
            return
        self.seen.add((variant, technique))
        self.rows.append({"word": word, "variant": variant, "technique": technique})

    def close(self):
        with open(self.path, "w", encoding="utf-8") as f:
            for row in self.rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"{self.path}: {len(self.rows)}")


def interior(word):
    return list(range(1, len(word) - 1))


def replace_at(word, positions, char):
    chars = list(word)
    for p in positions:
        chars[p] = char
    return "".join(chars)


def masks_star():
    s = Sink("masks_star")
    for w in top:
        n = len(w)
        if n < 3:
            continue
        s.add(w, "*" + w[1:], "mask*:first")
        s.add(w, w[:-1] + "*", "mask*:last")
        mids = interior(w)
        for p in rng.sample(mids, min(3, len(mids))):
            s.add(w, replace_at(w, [p], "*"), "mask*:mid1")
        adj = [p for p in range(1, n - 2)]
        for p in rng.sample(adj, min(2, len(adj))):
            s.add(w, replace_at(w, [p, p + 1], "*"), "mask*:mid2adj")
        pairs = [(a, b) for a in mids for b in mids if b > a + 1]
        for a, b in rng.sample(pairs, min(2, len(pairs))):
            s.add(w, replace_at(w, [a, b], "*"), "mask*:mid2split")
        if n >= 5:
            tri = [p for p in range(1, n - 3)]
            for p in rng.sample(tri, min(2, len(tri))):
                s.add(w, replace_at(w, [p, p + 1, p + 2], "*"), "mask*:mid3adj")
            s.add(w, w[0] + "*" * (n - 2) + w[-1], "mask*:keep_first_last")
        s.add(w, w[0] + "*" * (n - 1), "mask*:one_visible_first")
        s.add(w, "*" * (n - 1) + w[-1], "mask*:one_visible_last")
        s.add(w, w[:-2] + "**", "mask*:suffix2")
        if n >= 5:
            s.add(w, w[:-3] + "***", "mask*:suffix3")
        s.add(w, "**" + w[2:], "mask*:prefix2")
        vowel_pos = [p for p, c in enumerate(w) if c in VOWELS]
        if vowel_pos:
            s.add(w, replace_at(w, vowel_pos, "*"), "mask*:all_vowels")
            first_inner = [p for p in vowel_pos if 0 < p < n - 1]
            if first_inner:
                s.add(w, replace_at(w, first_inner[:1], "*"), "mask*:first_inner_vowel")
        for count in (3, 4):
            if n > count + 1:
                s.add(w, w[0] + "*" * count + w[count + 1:], "mask*:after_first_" + str(count))
    for w in rng.sample(allw, 600):
        n = len(w)
        if n < 4:
            continue
        vowel_pos = [p for p, c in enumerate(w) if c in VOWELS and 0 < p < n - 1]
        if vowel_pos:
            s.add(w, replace_at(w, vowel_pos[:1], "*"), "mask*:allwords_first_inner_vowel")
            s.add(w, replace_at(w, vowel_pos, "*"), "mask*:allwords_inner_vowels")
    s.close()


MASK_CHARS = {
    "hash": "#", "percent": "%", "question": "?", "middot": "\u00b7", "bullet": "\u2022",
    "ellipsis": "\u2026", "black_circle": "\u25cf", "white_circle": "\u25cb", "heavy_asterisk": "\u2731",
    "black_star": "\u2605", "white_star": "\u2606", "heart_suit": "\u2665", "white_heart": "\u2661",
    "heavy_heart": "\u2764", "times": "\u00d7", "heavy_x": "\u2716", "asterisk_op": "\u2217",
    "low_asterisk": "\u204e", "fullwidth_star": "\uff0a", "small_asterisk": "\ufe61",
    "arabic_star": "\u066d", "star_op": "\u22c6", "six_star": "\u2736", "dash": "-", "en_dash": "\u2013",
    "em_dash": "\u2014", "underscore": "_", "dot": ".", "tilde": "~", "apostrophe": "'",
    "right_quote": "\u2019", "backtick": "`", "caret": "^", "dquote": '"', "at_as_mask": "@",
    "dollar_as_mask": "$", "bang_as_mask": "!", "plus_as_mask": "+", "amp": "&", "equals": "=",
    "x_letter": "x", "zero_as_mask": "0", "box": "\u25a0", "square_white": "\u25a1",
}


def mask_chars():
    s = Sink("mask_chars")
    words = [w for w in top if len(w) >= 4][:45]
    for name, ch in MASK_CHARS.items():
        for w in words:
            n = len(w)
            vowel_pos = [p for p, c in enumerate(w) if c in VOWELS and 0 < p < n - 1]
            p = vowel_pos[0] if vowel_pos else n // 2
            s.add(w, replace_at(w, [p], ch), "maskchar:" + name + ":one")
        for w in words[:20]:
            n = len(w)
            p = max(1, min(n - 3, n // 2 - 1))
            s.add(w, replace_at(w, [p, p + 1], ch), "maskchar:" + name + ":two")
            vowel_pos = [q for q, c in enumerate(w) if c in VOWELS and 0 < q < n - 1]
            if len(vowel_pos) >= 2:
                s.add(w, replace_at(w, vowel_pos, ch), "maskchar:" + name + ":vowels")
    runs = {"fuck": ["f__k", "f___", "f_ck", "f__", "f___k", "f____"], "shit": ["s__t", "sh_t", "s___", "s**t"],
            "bitch": ["b__ch", "b___h", "b_tch", "b____"], "cunt": ["c__t", "c_nt", "c___"],
            "nigger": ["n____r", "n__ger", "n_gger", "n-----"], "asshole": ["a__hole", "a-hole", "a--hole", "a**hole"],
            "fucking": ["f__king", "f_cking", "f---ing", "f--king", "f-cking", "f***ing", "f**king"],
            "motherfucker": ["motherf__ker", "motherf---er", "mother-f---er", "motherf***er", "m-----f-----"],
            "faggot": ["f_ggot", "f__got", "f-ggot", "f--got"], "whore": ["wh_re", "wh-re", "wh__e"],
            "slut": ["sl_t", "sl-t", "s--t"], "twat": ["tw_t", "tw-t"], "piss": ["p_ss", "p-ss", "p--s"],
            "bullshit": ["bulls__t", "bullsh_t", "bulls--t", "bullsh-t"], "dickhead": ["d_ckhead", "d-ckhead"],
            "pussies": ["p_ssies", "p-ssies"], "cocksucker": ["c_cksucker", "c--ksucker", "c-cksucker"]}
    for w, variants in runs.items():
        for v in variants:
            s.add(w, v, "maskchar:runs_dash_underscore")
    s.close()


def leet_table():
    s = Sink("leet_table")
    for w in top:
        n = len(w)
        for p, c in enumerate(w):
            for sub in TABLE.get(c, []):
                variant = w[:p] + sub + w[p + 1:]
                where = "first" if p == 0 else "last" if p == n - 1 else "mid"
                s.add(w, variant, "leet1:" + where)
                if where == "mid" and sub in "!|(+@$":
                    s.add(w, variant.upper(), "leet1:upper")
        positions = [p for p, c in enumerate(w) if c in TABLE]
        pairs = list(itertools.combinations(positions, 2))
        for a, b in rng.sample(pairs, min(3, len(pairs))):
            chars = list(w)
            chars[a] = rng.choice(TABLE[w[a]])
            chars[b] = rng.choice(TABLE[w[b]])
            s.add(w, "".join(chars), "leet2:random")
        for _ in range(3):
            chars = [rng.choice(TABLE[c]) if c in TABLE else c for c in w]
            v = "".join(chars)
            s.add(w, v, "leetall:random")
            s.add(w, v.upper(), "leetall:upper")
        for _ in range(2):
            chars = []
            for c in w:
                symbols = [x for x in TABLE.get(c, []) if not x.isdigit()]
                chars.append(rng.choice(symbols) if symbols else c)
            s.add(w, "".join(chars), "leetall:symbols_only")
            chars = []
            for c in w:
                digits = [x for x in TABLE.get(c, []) if x.isdigit()]
                chars.append(rng.choice(digits) if digits else c)
            s.add(w, "".join(chars), "leetall:digits_only")
        v = "".join(ch.upper() if rng.random() < 0.5 else ch for ch in w)
        chars = list(v)
        if positions:
            p = rng.choice(positions)
            chars[p] = rng.choice(TABLE[w[p]])
        s.add(w, "".join(chars), "leet1:mixed_case")
    for w in rng.sample(allw, 900):
        positions = [p for p, c in enumerate(w) if c in TABLE and 0 < p < len(w) - 1]
        if positions:
            p = rng.choice(positions)
            s.add(w, w[:p] + rng.choice(TABLE[w[p]]) + w[p + 1:], "leet1:allwords_mid")
        chars = [rng.choice(TABLE[c]) if c in TABLE and rng.random() < 0.6 else c for c in w]
        s.add(w, "".join(chars), "leet:allwords_dense60")
    s.close()


NONTABLE = {
    "a": ["^", "\u2206", "\u039b", "\u00e6"], "b": ["\u00df", "\u0180"], "c": ["<", "{", "[", "\u00a9", "\u20ac"],
    "d": ["\u2202", "\u00f0", "\u0111"], "e": ["\u20ac", "\u00a3", "&", "\u2211", "\u03b5"],
    "g": ["&"], "h": ["\u0127"], "i": ["\u00a1", "\u00a6", "]", "\u2020"], "k": ["\u0138"],
    "l": ["\u00a3", "\u0142", "\u00a6", "/", "\\"], "n": ["\u03c0", "\u014b", "\u2229"],
    "o": ["\u00b0", "\u00f8", "\u00a4", "\u25cb", "\u2299", "\u03c3", "\u263a", "\u2665"],
    "p": ["\u00b6", "\u00fe"], "r": ["\u00ae", "\u042f"], "s": ["\u00a7", "\u222b", "2", "z"],
    "t": ["\u2020", "\u0167", "\u2534"], "u": ["\u00b5", "\u028a", "v"], "x": ["\u00d7", "\u2717"],
    "y": ["\u00a5", "\u03c8"], "z": ["2", "\u017e"], "w": ["\u03c9", "\u0448"],
}


def leet_nontable():
    s = Sink("leet_nontable")
    for w in top:
        n = len(w)
        done = set()
        for p, c in enumerate(w):
            if c in done:
                continue
            done.add(c)
            for sub in NONTABLE.get(c, []):
                where = "first" if p == 0 else "last" if p == n - 1 else "mid"
                code = "U+%04X" % ord(sub) if ord(sub) > 127 else repr(sub)
                s.add(w, w[:p] + sub + w[p + 1:], "nontable:" + c + ":" + code)
    s.close()


MULTI = {
    "a": ["/\\", "/-\\", "^"], "b": ["|3", "13", "|8"], "d": ["[)", "|)", "cl"], "e": ["[-"],
    "f": ["ph", "|="], "g": ["(_+"], "h": ["|-|", "}{", "]-[", ")-(", "#"], "i": ["]["],
    "k": ["|<", "|{", "|("], "l": ["|_"], "m": ["|\\/|", "/\\/\\", "nn", "rn"], "n": ["|\\|", "/\\/"],
    "o": ["()", "[]", "<>"], "p": ["|*", "|>", "|o"], "r": ["|2", "|?"], "t": ["-|-", "']['"],
    "u": ["|_|", "(_)", "\\_/", "v"], "v": ["\\/"], "w": ["vv", "\\/\\/", "uu", "\\^/"], "x": ["><", ")("],
    "y": ["`/"], "c": ["<", "(", "k"], "s": ["z"],
}


def leet_multichar():
    s = Sink("leet_multichar")
    for w in top:
        n = len(w)
        done = set()
        for p, c in enumerate(w):
            if c in done:
                continue
            done.add(c)
            for sub in MULTI.get(c, []):
                where = "first" if p == 0 else "last" if p == n - 1 else "mid"
                s.add(w, w[:p] + sub + w[p + 1:], "multi:" + c + ":" + sub)
    s.close()


SHORT = ["ass", "shit", "fuck", "cunt", "piss", "slut", "twat", "porn", "turd", "jizz", "arse", "clit",
         "kike", "pedo", "cuck", "wtf", "stfu", "gtfo", "omfg", "nigs", "spik", "yid"]


def short_words():
    s = Sink("short_words")
    for w in SHORT:
        options = []
        for c in w:
            options.append([c] + TABLE.get(c, []) + ["*"])
        combos = list(itertools.product(*options))
        rng.shuffle(combos)
        for combo in combos[:110]:
            v = "".join(combo)
            stars = v.count("*")
            subs = sum(1 for a, b in zip(v, w) if a != b and a != "*")
            label = "short:" + ("masks" if stars and not subs else "subs" if subs and not stars else "mixed")
            s.add(w, v, label)
            if rng.random() < 0.1:
                s.add(w, v.upper(), "short:upper")
    for v in ["a$$", "@ss", "@$$", "a55", "4ss", "455", "a$s", "as$", "@s$", "a5s", "4$$", "@55", "A$$", "@SS",
              "a$$$", "@$$$", "a**", "*ss", "as*", "a$$!", "a$$.", "@$$.", "a$$,", "a5$", "4$s"]:
        s.add("ass", v, "short:ass_curated")
    s.close()


def repeated():
    s = Sink("repeated")
    for w in top:
        positions = [p for p, c in enumerate(w) if c in TABLE and 0 < p < len(w) - 1]
        for p in positions[:2]:
            sub = TABLE[w[p]][-1]
            for k in (2, 3, 4):
                s.add(w, w[:p] + sub * k + w[p + 1:], "repeat:sub_x" + str(k))
        mids = interior(w)
        if mids:
            p = mids[len(mids) // 2]
            for k in (3, 4, 5):
                s.add(w, w[:p] + "*" * k + w[p + 1:], "repeat:mask_x" + str(k) + "_for1")
        if len(w) >= 3:
            s.add(w, w[:-1] + w[-1] * 4 + "*", "repeat:stretch_end_mask")
            v = w[0] + "*" + w[2:]
            s.add(w, v[:1] + v[1] + v[2] * 3 + v[3:], "repeat:mask_then_stretch")
            vv = [ch * 2 if ch in TABLE else ch for ch in w]
            sub = "".join(rng.choice(TABLE[ch[0]]) * len(ch) if ch[0] in TABLE else ch for ch in vv)
            s.add(w, sub, "repeat:doubled_subs")
    s.close()


def mixed_density():
    s = Sink("mixed_density")
    for w in top:
        for p_sub in (0.34, 0.5, 0.75):
            for _ in range(2):
                chars = []
                for c in w:
                    r = rng.random()
                    if c in TABLE and r < p_sub:
                        chars.append(rng.choice(TABLE[c]))
                    elif r < p_sub * 0.25:
                        chars.append("*")
                    else:
                        chars.append(c)
                s.add(w, "".join(chars), "mixed:p" + str(int(p_sub * 100)))
    s.close()


def glued():
    s = Sink("glued")
    masked = {"fuck": ["f*ck", "f**k", "fu(k", "f#ck"], "shit": ["sh*t", "sh!t", "sh1t", "$hit"],
              "bitch": ["b*tch", "b!tch", "b1tch"], "asshole": ["a$$hole", "a**hole"], "cunt": ["c*nt"],
              "nigger": ["n1gger", "n*gger"], "fucking": ["f*cking", "fu(king"], "whore": ["wh0re"]}
    neighbors = ["what", "the", "this", "you", "lol", "omg", "oh", "no", "so", "u", "it", "off", "up", "yeah"]
    seps = [".", "..", "...", "!", "!!", "!!!", "_", "~", "|", "+", "$", "*", "#", "%", "!?", "?", ",", ":", ";", "/"]
    for w, vs in masked.items():
        for v in vs:
            for sep in seps:
                nb = rng.choice(neighbors)
                s.add(w, v + sep + nb, "glued:after:" + sep)
                nb = rng.choice(neighbors)
                s.add(w, nb + sep + v, "glued:before:" + sep)
    wraps = {"md_bold": ("**", "**"), "md_italic": ("*", "*"), "md_under": ("__", "__"), "md_ital_u": ("_", "_"),
             "md_strike": ("~~", "~~"), "spoiler": ("||", "||"), "code": ("`", "`"), "hashtag": ("#", ""),
             "mention": ("@", ""), "plus": ("+", ""), "dollar": ("$", ""), "parens": ("(", ")"),
             "quotes": ('"', '"'), "bang_end": ("", "!"), "q_end": ("", "?"), "dots_end": ("", "..."),
             "bangs_end": ("", "!!!"), "star_end": ("", "*"), "stars_end": ("", "**"), "hash_end": ("", "#")}
    for w, vs in masked.items():
        for v in vs:
            for name, (a, b) in wraps.items():
                s.add(w, a + v + b, "wrap:" + name)
    s.close()


masks_star()
mask_chars()
leet_table()
leet_nontable()
leet_multichar()
short_words()
repeated()
mixed_density()
glued()
