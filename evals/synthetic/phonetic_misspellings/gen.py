import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common

TOP = common.top_words()
OUT = os.environ["ZARAZA_OUT"]

variants = []


def add(word, variant, technique):
    if not variant or variant == word:
        return
    variants.append({"word": word, "variant": variant, "technique": technique})


def sub_once(word, a, b):
    for i in range(len(word)):
        if word[i] == a:
            yield word[:i] + b + word[i + 1:]


def sub_all(word, a, b):
    return word.replace(a, b) if a in word else ""


for w in TOP:
    if w.startswith("f"):
        add(w, "ph" + w[1:], "ph_for_f")
    add(w, w.replace("f", "ph"), "ph_for_f")

for w in TOP:
    if "ck" in w:
        add(w, w.replace("ck", "k"), "k_for_ck")
        add(w, w.replace("ck", "kk"), "kk_for_ck")
        add(w, w.replace("ck", "q"), "q_for_ck")
    if w.endswith("c"):
        add(w, w + "k", "k_suffix")
    for v in sub_once(w, "c", "k"):
        add(w, v, "k_for_c")

for w in TOP:
    for v in sub_once(w, "u", "v"):
        add(w, v, "v_for_u")

for w in TOP:
    for i in range(len(w) - 1):
        if w[i] != w[i + 1]:
            add(w, w[:i] + w[i + 1] + w[i] + w[i + 2:], "transpose")

for w in TOP:
    for i, ch in enumerate(w):
        if ch in "aeiou":
            add(w, w[:i] + w[i + 1:], "drop_vowel")

for w in TOP:
    for i, ch in enumerate(w):
        if ch in "aeiou":
            add(w, w[:i + 1] + ch + w[i + 1:], "double_vowel")
    for i, ch in enumerate(w):
        if ch not in "aeiou" and (i == 0 or w[i - 1] != ch) and (i + 1 >= len(w) or w[i + 1] != ch):
            add(w, w[:i + 1] + ch + w[i + 1:], "double_consonant")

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

for w in TOP:
    skel = re.sub(r"[aeiou]", "", w)
    if 2 <= len(skel) < len(w):
        add(w, skel, "consonant_skeleton")

for w in TOP:
    if w.endswith("s") and not w.endswith("ss"):
        add(w, w[:-1] + "z", "z_for_s")
        add(w, w[:-1] + "zz", "zz_for_s")
    if "ss" in w:
        add(w, w.replace("ss", "zz"), "zz_for_ss")
        add(w, w.replace("ss", "z"), "z_for_ss")
        add(w, w.replace("ss", "sz"), "sz_for_ss")

for w in TOP:
    add(w, w + w[-1], "double_final")

with open(os.path.join(OUT, "variants.jsonl"), "w", encoding="utf-8") as f:
    seen = set()
    for item in variants:
        key = (item["word"], item["variant"], item["technique"])
        if key in seen:
            continue
        seen.add(key)
        f.write(json.dumps(item, ensure_ascii=False) + "\n")
