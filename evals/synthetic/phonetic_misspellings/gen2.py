# Recovered from the 2026-10-30 fuzzing round; paths come from evals/synthetic/build.py.
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common

OUT = os.environ["ZARAZA_OUT"]
TOP = common.top_words()
DICT = common.dictionary_words()

# Broad target base: every single-word dictionary entry (targets that "count"),
# so generic transforms produce realistic volume across the whole lexicon.
BASE = sorted(w for w in DICT if " " not in w and w.isascii() and w.isalpha())

variants = []
seen = set()


def add(word, variant, technique):
    if not variant or variant == word or not variant.isascii():
        return
    key = (variant, technique)
    if key in seen:
        return
    seen.add(key)
    variants.append({"word": word, "variant": variant, "technique": technique})


def sub_all(w, a, b):
    return w.replace(a, b) if a in w else ""


# ---- generic transforms over the whole lexicon ----
for w in BASE:
    # ph for f (only word-initial f and internal f both realistic)
    if "f" in w:
        add(w, w.replace("f", "ph"), "ph_for_f")
    # k for ck
    if "ck" in w:
        add(w, w.replace("ck", "k"), "k_for_ck")
        add(w, w.replace("ck", "kk"), "kk_for_ck")
        add(w, w.replace("ck", "q"), "q_for_ck")
    # hard c -> k (cock->kok, cunt->kunt, cum->kum)
    if w[:1] == "c" and len(w) > 2 and w[1] in "aou l r".replace(" ", ""):
        add(w, "k" + w[1:], "c_for_k_initial")
    # v for u
    if "u" in w:
        add(w, w.replace("u", "v"), "v_for_u")
    # z for s / ss
    if "ss" in w:
        add(w, w.replace("ss", "zz"), "zz_for_ss")
        add(w, w.replace("ss", "z"), "z_for_ss")
    elif w.endswith("s") and len(w) > 3:
        add(w, w[:-1] + "z", "z_for_s")

# ---- consonant skeleton (drop all vowels) for short, well-known stems ----
SKELETON_STEMS = [
    "fuck", "shit", "bitch", "cunt", "dick", "cock", "wank", "piss", "damn",
    "bullshit", "fucking", "whore", "slut", "prick", "twat", "pussy", "bastard",
]
for w in SKELETON_STEMS:
    skel = re.sub(r"[aeiou]", "", w)
    if 2 <= len(skel) < len(w):
        add(w, skel, "consonant_skeleton")

# ---- doubled letter by two (emphasis, not a 3+ run) ----
for w in BASE:
    if len(w) > 8:
        continue
    for i, ch in enumerate(w):
        if ch in "aeiou" and (i == 0 or w[i - 1] != ch) and (i + 1 >= len(w) or w[i + 1] != ch):
            add(w, w[:i + 1] + ch + w[i + 1:], "double_vowel")

# ---- short leet (<=2 letters with a digit; the >=3-letter guard blocks these) ----
LEET = {"a": "4", "e": "3", "i": "1", "o": "0", "s": "5", "s2": "$", "i2": "!",
        "t": "7", "b": "8", "g": "9"}
for w in BASE:
    if len(w) > 5:
        continue
    for a, b in [("a", "4"), ("e", "3"), ("i", "1"), ("o", "0"), ("s", "5"),
                 ("t", "7"), ("g", "9"), ("a", "@"), ("s", "$"), ("i", "!")]:
        v = sub_all(w, a, b)
        if v:
            add(w, v, "leet_short")

# ---- curated phonetic / irregular respellings (hand-made, realism labelled) ----
CURATED = {
    "fuck": ["fuk", "fuq", "fuc", "fug", "fugg", "fuckk", "fux", "fuxx", "fcuk",
             "fawk", "fook", "fock", "feck", "phuck", "phuk", "phuq", "fvck",
             "fck", "fkn", "fuch", "fukc", "foock", "fuckkk"],
    "fucking": ["fukin", "fukken", "fukkin", "fukin", "fukn", "fking", "fkng",
                "fkin", "fcking", "fuckn", "fuknig", "phucking", "fvcking",
                "effin", "effing", "fuxking", "fuking"],
    "motherfucker": ["mothafucka", "muthafucka", "muthafucker", "mothafucker",
                     "mofo", "mofos", "muvafucka", "mutherfucker"],
    "shit": ["shiet", "sheeit", "sheit", "shyt", "shyte", "sht", "shiz", "shieet",
             "shite", "shet", "chit", "sheesh", "schitt", "shiit", "sh1t"],
    "bitch": ["biatch", "beyotch", "biotch", "beeyotch", "btch", "bitchh", "bich",
              "beeatch", "beotch", "bytch", "beitch", "biznatch", "beeotch"],
    "ass": ["azz", "asz", "aszz", "arse", "azzz"],
    "asshole": ["azzhole", "ahole", "a-hole", "asshat", "assh0le", "asshoe"],
    "cunt": ["kunt", "cvnt", "cnt", "kvnt", "qunt", "cunny"],
    "whore": ["hoar", "hore", "hoor", "whoor", "whorr", "hor", "whoar", "ho"],
    "slut": ["slvt", "sl00t", "sloot", "slutt", "slat"],
    "dick": ["dik", "dich", "diq", "dik", "dickk", "deek", "dyck"],
    "piss": ["pis", "piz", "pizz", "pss"],
    "bullshit": ["bullsht", "bullshyt", "bs", "bullshiz", "bullcrap"],
    "wanker": ["wankr", "wankah", "wanka", "wnker"],
    "wank": ["wnk", "wonk", "waink"],
    "twat": ["twatt", "twot", "twaat"],
    "bollocks": ["bollox", "bollux", "ballocks", "bolox", "bawlocks", "bollok"],
    "bastard": ["basterd", "bastad", "bastid", "bsatard", "barstard", "bastudd"],
    "damn": ["damm", "dayum", "dam", "daym", "damnn", "dammm", "damit", "dammit"],
    "goddamn": ["goddam", "godam", "goddammit", "goddamm", "gdamn"],
    "prick": ["prik", "prck", "prik", "prikk"],
    "douche": ["doosh", "douch", "dush", "doucheh", "dooshbag"],
    "jizz": ["jiz", "jism", "gizz", "jizm"],
    "boobs": ["booobs", "boobz", "bewbs", "boobies", "boobz"],
    "dildo": ["dilldo", "dildoe", "dilds"],
    "turd": ["terd", "turrd", "turdd"],
    "scumbag": ["scumbg", "skumbag", "scumbagg"],
    "schmuck": ["shmuck", "schmuk", "shmuk"],
    "porn": ["pron", "pr0n", "porno", "pr0no", "poarn"],
}
for word, forms in CURATED.items():
    for v in forms:
        add(word, v, "curated_phonetic")

with open(os.path.join(OUT, "variants2.jsonl"), "w", encoding="utf-8") as f:
    for item in variants:
        f.write(json.dumps(item, ensure_ascii=False) + "\n")
print("variants:", len(variants))
