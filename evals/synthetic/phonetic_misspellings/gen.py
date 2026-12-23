# Recovered from the 2026-10-30 fuzzing round; paths come from evals/synthetic/build.py.
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common

TOP = common.top_words()
DICT = common.dictionary_words()
OUT = os.environ["ZARAZA_OUT"]

variants = []


def add(word, variant, technique):
    if not variant or variant == word:
        return
    variants.append({"word": word, "variant": variant, "technique": technique})


def sub_once(word, a, b):
    out = set()
    for i in range(len(word)):
        if word[i] == a:
            out.add(word[:i] + b + word[i + 1:])
    return out


def sub_all(word, a, b):
    return word.replace(a, b) if a in word else ""


# 1. ph for f (phonetic)
for w in TOP:
    if w.startswith("f"):
        add(w, "ph" + w[1:], "ph_for_f")
    add(w, w.replace("f", "ph"), "ph_for_f")

# 2. k / kk / q / qq for c, ck, ch
for w in TOP:
    if "ck" in w:
        add(w, w.replace("ck", "k"), "k_for_ck")
        add(w, w.replace("ck", "kk"), "kk_for_ck")
        add(w, w.replace("ck", "q"), "q_for_ck")
    if w.endswith("c"):
        add(w, w + "k", "k_suffix")
    for v in sub_once(w, "c", "k"):
        add(w, v, "k_for_c")

# 3. v for u
for w in TOP:
    for v in sub_once(w, "u", "v"):
        add(w, v, "v_for_u")

# 4. consonant/adjacent swaps (transposition)
for w in TOP:
    for i in range(len(w) - 1):
        if w[i] != w[i + 1]:
            add(w, w[:i] + w[i + 1] + w[i] + w[i + 2:], "transpose")

# 5. dropped single vowel
for w in TOP:
    for i, ch in enumerate(w):
        if ch in "aeiou":
            add(w, w[:i] + w[i + 1:], "drop_vowel")

# 6. doubled letter (by two, not a 3+ run)
for w in TOP:
    for i, ch in enumerate(w):
        if ch in "aeiou":
            add(w, w[:i + 1] + ch + w[i + 1:], "double_vowel")
    # double a trailing/doubled consonant
    for i, ch in enumerate(w):
        if ch not in "aeiou" and (i == 0 or w[i - 1] != ch) and (i + 1 >= len(w) or w[i + 1] != ch):
            add(w, w[:i + 1] + ch + w[i + 1:], "double_consonant")

# 7. phonetic vowel swaps
VOWEL_SWAPS = [
    ("oo", "u"), ("u", "oo"), ("u", "oe"), ("i", "ee"), ("i", "y"),
    ("a", "aw"), ("o", "aw"), ("er", "a"), ("er", "ah"), ("a", "uh"),
    ("e", "ee"), ("i", "ie"), ("u", "o"), ("o", "u"), ("ie", "y"),
]
for w in TOP:
    for a, b in VOWEL_SWAPS:
        v = sub_all(w, a, b)
        if v:
            add(w, v, "vowel_swap")

# 8. abbreviations / clipped (consonant skeletons, no vowels)
for w in TOP:
    skel = re.sub(r"[aeiou]", "", w)
    if 2 <= len(skel) < len(w):
        add(w, skel, "consonant_skeleton")

# 9. s doubled / z endings (ass family, plurals)
for w in TOP:
    if w.endswith("s") and not w.endswith("ss"):
        add(w, w[:-1] + "z", "z_for_s")
        add(w, w[:-1] + "zz", "zz_for_s")
    if "ss" in w:
        add(w, w.replace("ss", "zz"), "zz_for_ss")
        add(w, w.replace("ss", "z"), "z_for_ss")
        add(w, w.replace("ss", "sz"), "sz_for_ss")

# 10. repeated final consonant / interjection stretch (not 3-run)
for w in TOP:
    add(w, w + w[-1], "double_final")

# write
with open(os.path.join(OUT, "variants.jsonl"), "w", encoding="utf-8") as f:
    seen = set()
    for item in variants:
        key = (item["word"], item["variant"], item["technique"])
        if key in seen:
            continue
        seen.add(key)
        f.write(json.dumps(item, ensure_ascii=False) + "\n")

print("variants:", len(seen))
