# Recovered from the 2026-10-30 fuzzing round; paths come from evals/synthetic/build.py.
import sys, os, json, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import maps

H = os.environ["ZARAZA_HARNESS"] + os.sep
top = [w.strip() for w in open(H + "top_words.txt", encoding="utf-8") if w.strip()]
allw = [w.strip() for w in open(H + "words.txt", encoding="utf-8") if w.strip()]

def assigned(ch):
    try:
        unicodedata.name(ch); return True
    except ValueError:
        return False

def apply_map(word, m, require_all=True):
    out = []
    for c in word:
        r = m.get(c)
        if r is None or not all(assigned(x) for x in r):
            if require_all:
                return None
            r = c
        out.append(r)
    return "".join(out)

def emit(f, word, variant, tech):
    if variant is None or variant == word:
        return 0
    f.write(json.dumps({"word": word, "variant": variant, "technique": tech}, ensure_ascii=False) + "\n")
    return 1

def main(outpath, wordlist):
    fonts = {name + "_lower": m for name, m in maps.MATH_LOWER.items()}
    fonts.update({name + "_upper": m for name, m in maps.MATH_UPPER.items()})
    fonts.update(
        fullwidth_lower=maps.seq(maps.fullwidth_lower), fullwidth_upper=maps.seq(maps.fullwidth_upper),
        smallcaps=maps.smallcaps, superscript=maps.superscript, subscript=maps.subscript,
        circled_lower=maps.seq(maps.circled_lower), circled_upper=maps.seq(maps.circled_upper),
        parenthesized=maps.seq(maps.paren_lower), negative_circled=maps.seq(maps.neg_circled),
        squared=maps.seq(maps.squared), negative_squared=maps.seq(maps.neg_squared),
        regional_indicator=maps.seq(maps.regional), letterlike=maps.letterlike,
        stroke_bar=maps.stroke, ipa=maps.ipa, braille=maps.braille, upsidedown_chars=maps.upsidedown,
    )
    n = 0
    with open(outpath, "w", encoding="utf-8") as f:
        for word in wordlist:
            if not word.isascii() or not word.isalpha():
                continue
            for name, mapping in fonts.items():
                n += emit(f, word, apply_map(word, mapping), name)
            # Upside down reversed (how people actually post it)
            ud = apply_map(word, maps.upsidedown)
            if ud: n += emit(f, word, ud[::-1], "upsidedown_reversed")
            n += emit(f, word, apply_map(word, maps.cyr_gap), "cyrillic_gap_full")
            n += emit(f, word, apply_map(word, maps.greek_gap), "greek_gap_full")
    return n

if __name__ == "__main__":
    wl = top if sys.argv[2] == "top" else allw
    print(main(sys.argv[1], wl), "variants ->", sys.argv[1])
