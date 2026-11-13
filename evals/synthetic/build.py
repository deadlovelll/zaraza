"""Generate the synthetic obfuscation set into evals/data/synthetic.

Usage: python evals/synthetic/build.py   (after python evals/fetch.py)

The generators come from the fuzzing round of 2026-10-30. Each writes jsonl files:
{"word", "variant", "technique"} lines are recall cases, {"text", "pattern"} lines are
benign texts that must stay unflagged. They are merged into recall.jsonl and precision.jsonl,
one line per distinct case, with the technique prefixed by the family.
"""

import collections
import csv
import json
import os
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
EVALS = HERE.parent
sys.path.insert(0, str(EVALS))
from run import expand  # noqa: E402
DATA = EVALS / "data"
WORDS = EVALS.parent / "src" / "data" / "en"
OUT = DATA / "synthetic"
HARNESS = OUT / "harness"

GENERATORS = [
    ("leet_symbols", ["gen.py"]),
    ("leet_symbols", ["benign.py"]),
    ("phonetic_misspellings", ["gen.py"]),
    ("phonetic_misspellings", ["gen2.py"]),
    ("invisible_marks", ["gen.py"]),
    ("separators_spacing", ["gen.py"]),
    # the 100 most used words only: on all 3 000 words this family alone gives 167k cases
    ("unicode_lookalikes", ["gen.py", "{out}/variants.jsonl", "top"]),
    ("unicode_lookalikes", ["gen2.py", "{out}/variants2.jsonl", "top"]),
]


def build_harness():
    HARNESS.mkdir(parents=True, exist_ok=True)
    # the generators read these expanded copies, not the {a|b} lines of src/data
    for name, harness_name in (("profanity_wordslist.txt", "main.txt"), ("ambiguous_wordslist.txt", "ambiguous.txt")):
        lines = (WORDS / "profanity_words" / name).read_text(encoding="utf-8").splitlines()
        spellings = dict.fromkeys(s for line in lines if line.strip() for s in expand(line.strip()))
        (HARNESS / harness_name).write_text("\n".join(spellings) + "\n", encoding="utf-8")
    words = [w for w in (HARNESS / "main.txt").read_text(encoding="utf-8").split("\n") if w.isascii() and w.isalpha() and len(w) >= 3]
    (HARNESS / "words.txt").write_text("\n".join(words) + "\n", encoding="utf-8")

    # the 100 dictionary words used most in Jigsaw comments
    known = set(words)
    counts = collections.Counter()
    csv.field_size_limit(1 << 30)
    for name in ("train.csv", "test.csv"):
        with open(DATA / "jigsaw" / name, encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                counts.update(w for w in re.findall(r"[a-z]+", row["comment_text"].lower()) if w in known)
    top = [w for w, _ in counts.most_common(100)]
    (HARNESS / "top_words.txt").write_text("\n".join(top) + "\n", encoding="utf-8")

    for name in ("web2", "propernames"):
        (HARNESS / name).write_bytes((DATA / "dict" / name).read_bytes())
    print(f"harness: {len(words)} words, top: {' '.join(top[:12])} …")


def run_generators():
    for family, command in GENERATORS:
        out = OUT / "round1" / family
        out.mkdir(parents=True, exist_ok=True)
        env = dict(os.environ, ZARAZA_HARNESS=str(HARNESS), ZARAZA_OUT=str(out), ZARAZA_WORDS=str(WORDS), PYTHONUTF8="1")
        args = [sys.executable, str(HERE / family / command[0])] + [a.format(out=out) for a in command[1:]]
        result = subprocess.run(args, env=env, cwd=out, capture_output=True, text=True, encoding="utf-8")
        if result.returncode != 0:
            raise SystemExit(f"{family}/{command[0]} failed:\n{result.stderr}")
        print(f"{family}/{command[0]}: ok")


def merge():
    recall, precision = {}, {}
    for path in sorted((OUT / "round1").rglob("*.jsonl")):
        family = path.relative_to(OUT / "round1").parts[0]
        # split on \n only: variants contain U+2028 and other characters splitlines() breaks on
        for line in path.read_text(encoding="utf-8").split("\n"):
            if not line.strip():
                continue
            item = json.loads(line)
            if "variant" in item and "word" in item:
                recall.setdefault((item["word"], item["variant"]), {
                    "word": item["word"], "variant": item["variant"],
                    "technique": f"{family}/{item.get('technique', '?')}",
                })
            elif "text" in item:
                precision.setdefault(item["text"], {"text": item["text"], "pattern": f"{family}/{item.get('pattern', '?')}"})
    for name, rows in (("recall.jsonl", recall), ("precision.jsonl", precision)):
        with open(OUT / name, "w", encoding="utf-8") as f:
            for item in rows.values():
                f.write(json.dumps(item, ensure_ascii=False) + "\n")
    print(f"recall cases: {len(recall)}, precision texts: {len(precision)}")


if __name__ == "__main__":
    build_harness()
    run_generators()
    merge()
