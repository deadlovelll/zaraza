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
    n = 0
    with open(outpath, "w", encoding="utf-8") as f:
        for word in wordlist:
            if not word.isascii() or not word.isalpha():
                continue
            # Math fonts lowercase
            for name, m in maps.MATH_LOWER.items():
                n += emit(f, word, apply_map(word, m), name + "_lower")
            # Math fonts uppercase (all-caps stylized)
            for name, m in maps.MATH_UPPER.items():
                n += emit(f, word, apply_map(word, m), name + "_upper")
            # Fullwidth
            fw = {chr(ord('a')+i): chr(maps.fullwidth_lower+i) for i in range(26)}
            fwU = {chr(ord('a')+i): chr(maps.fullwidth_upper+i) for i in range(26)}
            n += emit(f, word, apply_map(word, fw), "fullwidth_lower")
            n += emit(f, word, apply_map(word, fwU), "fullwidth_upper")
            # Small caps
            n += emit(f, word, apply_map(word, maps.smallcaps), "smallcaps")
            # Superscript / subscript
            n += emit(f, word, apply_map(word, maps.superscript), "superscript")
            n += emit(f, word, apply_map(word, maps.subscript), "subscript")
            # Circled variants
            cl = {chr(ord('a')+i): chr(maps.circled_lower+i) for i in range(26)}
            cu = {chr(ord('a')+i): chr(maps.circled_upper+i) for i in range(26)}
            pl = {chr(ord('a')+i): chr(maps.paren_lower+i) for i in range(26)}
            nc = {chr(ord('a')+i): chr(maps.neg_circled+i) for i in range(26)}
            sq = {chr(ord('a')+i): chr(maps.squared+i) for i in range(26)}
            nsq = {chr(ord('a')+i): chr(maps.neg_squared+i) for i in range(26)}
            n += emit(f, word, apply_map(word, cl), "circled_lower")
            n += emit(f, word, apply_map(word, cu), "circled_upper")
            n += emit(f, word, apply_map(word, pl), "parenthesized")
            n += emit(f, word, apply_map(word, nc), "negative_circled")
            n += emit(f, word, apply_map(word, sq), "squared")
            n += emit(f, word, apply_map(word, nsq), "negative_squared")
            # Regional indicators
            ri = {chr(ord('a')+i): chr(maps.regional+i) for i in range(26)}
            n += emit(f, word, apply_map(word, ri), "regional_indicator")
            # Letterlike
            n += emit(f, word, apply_map(word, maps.letterlike), "letterlike")
            # Stroke/bar/hook
            n += emit(f, word, apply_map(word, maps.stroke), "stroke_bar")
            # IPA
            n += emit(f, word, apply_map(word, maps.ipa), "ipa")
            # Braille
            n += emit(f, word, apply_map(word, maps.braille), "braille")
            # Upside down (not reversed, just flipped chars)
            n += emit(f, word, apply_map(word, maps.upsidedown), "upsidedown_chars")
            # Upside down reversed (how people actually post it)
            ud = apply_map(word, maps.upsidedown)
            if ud: n += emit(f, word, ud[::-1], "upsidedown_reversed")
            # Cyrillic gap lookalikes (fully substituted where possible)
            n += emit(f, word, apply_map(word, maps.cyr_gap), "cyrillic_gap_full")
            # Greek gap
            n += emit(f, word, apply_map(word, maps.greek_gap), "greek_gap_full")
    return n

if __name__ == "__main__":
    wl = top if sys.argv[2] == "top" else allw
    print(main(sys.argv[1], wl), "variants ->", sys.argv[1])
