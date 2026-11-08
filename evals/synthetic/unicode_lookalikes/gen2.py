# Recovered from the 2026-10-30 fuzzing round; paths come from evals/synthetic/build.py.
import sys, os, json, unicodedata
H = os.environ["ZARAZA_HARNESS"] + os.sep
top = [w.strip() for w in open(H + "top_words.txt", encoding="utf-8") if w.strip()]
allw = [w.strip() for w in open(H + "words.txt", encoding="utf-8") if w.strip()]

# letter -> list of unmapped visual lookalikes (confirmed unmapped by survey), by family
CYR = {  # Cyrillic lowercase that the normalizer leaves unmapped
 'n': ['и','й','п','л'], 'r': ['я'], 'y': ['ч','ў'], 'u': ['ц'], 'e': ['э','з'],
 'd': ['д'], 'b': ['б'], 'x': ['ж'], 'w': ['щ'], 'o': ['ф'],
}
GREEK = {  # Greek lowercase unmapped
 'o': ['θ','σ' and 'θ'], 'a': ['λ'], 'n': ['π'], 'y': ['ψ'], 'e': ['ξ'], 'd': ['δ'],
}
GREEK = {'o': ['θ'], 'a': ['λ'], 'n': ['π'], 'y': ['ψ'], 'e': ['ξ'], 'd': ['δ']}
STROKE = {  # Latin letters with stroke/bar/hook that do not decompose
 'l': ['ł'], 'o': ['ø'], 'd': ['đ'], 'h': ['ħ'], 't': ['ŧ'], 'b': ['ƀ'], 'i': ['ɨ'],
 'u': ['ʉ'], 'g': ['ǥ'], 'c': ['ȼ'], 'e': ['ɇ'], 'j': ['ɉ'], 'r': ['ɍ'], 'y': ['ɏ'],
 'z': ['ƶ'], 'a': ['ⱥ'], 'm': ['ɱ'], 'n': ['ꞥ'], 's': ['ȿ'], 'p': ['ᵽ'], 'k': ['ꝁ'],
}

def emit(f, word, variant, tech):
    if variant is None or variant == word or not variant:
        return 0
    f.write(json.dumps({"word": word, "variant": variant, "technique": tech}, ensure_ascii=False) + "\n")
    return 1

def one_sub(word, fam):
    # replace each eligible position (one at a time) with first lookalike
    out = []
    for i, c in enumerate(word):
        if c in fam:
            out.append((i, word[:i] + fam[c][0] + word[i+1:]))
    return out

def all_sub(word, fam):
    # replace every eligible letter
    v = "".join(fam[c][0] if c in fam else c for c in word)
    return v

def main(outpath, wordlist, families):
    n = 0
    with open(outpath, "w", encoding="utf-8") as f:
        for word in wordlist:
            if not word.isascii() or not word.isalpha():
                continue
            for famname, fam in families.items():
                for i, v in one_sub(word, fam):
                    n += emit(f, word, v, famname + "_one")
                n += emit(f, word, all_sub(word, fam), famname + "_all")
    return n

FAMS = {"cyrillic": CYR, "greek": GREEK, "stroke": STROKE}
if __name__ == "__main__":
    wl = top if sys.argv[2] == "top" else allw
    print(main(sys.argv[1], wl, FAMS), "->", sys.argv[1])
