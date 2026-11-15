"""Label-free checks: where zaraza contradicts itself, and which ordinary words it hides.

Usage: python evals/selfcheck.py      # after python evals/fetch.py

1. Modes, on the eval texts (held-out sets left out): deobfuscate and ambiguous only add to
   default, both adds to each; censoring writes only '*', changes nothing the second time and
   doesn't depend on the batch, and in default and ambiguous mode lowercase or uppercase text hides
   at least as much (letter case only lets names through: Moby Dick). A broken rule is a bug,
   whatever the labels say.
2. Names and words, alone, in every mode: the English dictionary, US surnames and place names.
   A hidden one that is not a swear word is a false positive.

Counts are printed; examples go to evals/results/selfcheck.json.

Known and accepted (2026-11-13): ~250 texts change on a second pass, because a hidden word is no
word any more and the context of its neighbours shifts (you scum lowlife loser); ~5 differ between
modes where deobfuscate joins "scum bag" and a group + insult phrase no longer fits. Alone on a
line, edge words (moron, idiot) are hidden by design, so Moron the town is too.
"""

import collections
import csv
import difflib
import io
import json
import zipfile

from run import DATA, MODES, Detector, censored_positions, load_conda, load_hatecheck, load_jigsaw, load_mhs, load_social

EXAMPLES = 25


def texts():
    out = [text for text, _ in load_jigsaw()]
    out += [" ".join(tokens).replace("[SEPA]", "\n") for tokens, _ in load_conda()]
    out += [text for _, _, text in load_social()]
    out += [case["test_case"] for case in load_hatecheck()]
    out += [text for text, _, _ in load_mhs()]
    for corpus in ("gutenberg", "wikitext", "c4", "cc_news"):
        out += (DATA / "clean" / f"{corpus}.txt").read_text(encoding="utf-8").split("\n")[:200000]
    return [t for t in out if t]


def names():
    """Source name -> words that should stay visible unless they are swear words."""
    web2 = (DATA / "dict" / "web2").read_text(encoding="utf-8").split()
    proper = (DATA / "dict" / "propernames").read_text(encoding="utf-8").split()
    with zipfile.ZipFile(DATA / "dict" / "surnames.zip") as z:
        rows = csv.DictReader(io.TextIOWrapper(z.open("Names_2010Census.csv"), encoding="utf-8"))
        surnames = [r["name"].title() for r in rows if r["name"].isalpha()]
    with zipfile.ZipFile(DATA / "dict" / "places.zip") as z:
        places = {line.split("\t")[2] for line in io.TextIOWrapper(z.open("cities1000.txt"), encoding="utf-8")}
    return {"web2": web2, "propernames": proper, "surnames": surnames, "places": sorted(places)}


def main():
    detectors = {mode: Detector(mode).detector for mode in MODES}
    report = {}

    # 1. mode consistency
    items = texts()
    print(f"{len(items)} texts", flush=True)
    out = {mode: d.censor_batch(items) for mode, d in detectors.items()}
    broken = collections.defaultdict(list)

    def flag(rule, text, *outputs):
        # around the first place where the outputs part, or where one leaves the text
        ends = [text, *outputs]
        at = next((i for i in range(max(map(len, ends))) if len({s[i:i + 1] for s in ends}) > 1), 0)
        broken[rule].append([s[max(0, at - 80):at + 120] for s in ends])

    none = frozenset()  # shared, so a million unchanged texts cost no memory
    hidden = {mode: [censored_positions(t, o) if o != t else none for t, o in zip(items, outs)] for mode, outs in out.items()}
    for small, big in (("default", "deobfuscate"), ("default", "ambiguous"), ("deobfuscate", "both"), ("ambiguous", "both")):
        for t, a, b, oa, ob in zip(items, hidden[small], hidden[big], out[small], out[big]):
            if not a <= b:
                flag(f"{small} hides what {big} shows", t, oa, ob)
    for mode, d in detectors.items():
        again = d.censor_batch(out[mode])
        for t, o, o2 in zip(items, out[mode], again):
            # one star per visible letter, so invisible marks and ligatures change the length on purpose
            if o != t and (
                any(x != y and y != "*" for x, y in zip(t, o)) if len(o) == len(t)
                else any(set(o[j1:j2]) - {"*"} for op, _, _, j1, j2 in difflib.SequenceMatcher(None, t, o, autojunk=False).get_opcodes() if op != "equal")
            ):
                flag(f"{mode}: changes more than stars", t, o)
            elif o2 != o:
                flag(f"{mode}: second pass changes more", t, o, o2)
        for t, o in zip(items[::50], out[mode][::50]):
            alone = d.censor(t)
            if alone != o:
                flag(f"{mode}: alone differs from in a batch", t, alone, o)
    # deobfuscate reads case on purpose (FuckYou); the other two only to let names through (Moby Dick), and
    # lowercase or all-caps text has no names, so changing case may only hide more
    ascii_items = [(t, i) for i, t in enumerate(items) if t.isascii()]
    for mode in ("default", "ambiguous"):
        d = detectors[mode]
        for case in (str.lower, str.upper):
            for (t, i), o in zip(ascii_items, d.censor_batch([case(t) for t, _ in ascii_items])):
                if not hidden[mode][i] <= censored_positions(case(t), o):
                    flag(f"{mode}: {case.__name__}case hides less", t, out[mode][i], o)
    report["modes"] = {rule: {"count": len(found), "examples": found[:EXAMPLES]} for rule, found in broken.items()}
    for rule, found in sorted(broken.items()):
        print(f"{len(found):7d}  {rule}")

    # 2. ordinary words and names alone
    report["names"] = {}
    for source, words in names().items():
        for mode, d in detectors.items():
            hits = sorted({w for w, o in zip(words, d.censor_batch(words)) if o != w})
            report["names"][f"{source} {mode}"] = hits
            print(f"{len(hits):7d}  {source} hidden in {mode} (of {len(words)})")

    path = DATA.parent / "results" / "selfcheck.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"examples: {path}")


if __name__ == "__main__":
    main()
