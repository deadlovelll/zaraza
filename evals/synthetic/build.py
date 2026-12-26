import collections
import csv
import gzip
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
DATA = HERE.parent / "data"
WORDS = HERE.parents[1] / "src" / "data" / "en" / "profanity_words"
OUT = HERE.parent / "corpora"
DEFAULT_TOP = (
    "fuck shit fucking ass bitch bullshit asshole cunt dickhead motherfucker "
    "whore slut piss fucker wtf stfu gtfo lmfao omfg dumbass dipshit fucks "
    "fucked motherfucking fuckin fuckers bitching bitches assholes "
    "cunts sluts whores wanker cocksucker twat shithead shitty shits retard faggot"
).split()
GENERATORS = [
    ("leet_symbols", "gen.py"),
    ("leet_symbols", "benign.py"),
    ("phonetic_misspellings", "gen.py"),
    ("phonetic_misspellings", "gen2.py"),
    ("invisible_marks", "gen.py"),
    ("separators_spacing", "gen.py"),
    ("unicode_lookalikes", "gen.py", "variants.jsonl", "top"),
    ("unicode_lookalikes", "gen2.py", "variants2.jsonl", "top"),
]


def spellings(name):
    with (WORDS / f"{name}_wordslist.txt").open(encoding="utf-8") as lines:
        for line in lines:
            forms = [""]
            for i, part in enumerate(re.split(r"\{([^{}]*)\}", line.strip())):
                suffixes = part.split("|") if i % 2 else [part]
                forms = [base + suffix for base in forms for suffix in suffixes]
            yield from forms


def top_words(known):
    train = DATA / "jigsaw" / "train.csv"
    if not train.exists():
        return [word for word in DEFAULT_TOP if word in known]
    counts = collections.Counter()
    csv.field_size_limit(1 << 30)
    with train.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            counts.update(w for w in re.findall(r"[a-z]+", row["comment_text"].lower()) if w in known)
    return [word for word, _ in counts.most_common(100)]


def generate(work):
    main = dict.fromkeys(spellings("profanity"))
    words = [w for w in main if w.isascii() and w.isalpha() and len(w) >= 3]
    top = top_words(set(words))
    if not top:
        raise ValueError("empty top_words")
    for name, items in (("main", main), ("words", words), ("top_words", top)):
        (work / f"{name}.txt").write_text("\n".join(items) + "\n", encoding="utf-8")
    print("top_words", len(top), "train" if (DATA / "jigsaw/train.csv").exists() else "default")
    for family, script, *args in GENERATORS:
        out = work / family
        out.mkdir(exist_ok=True)
        env = dict(os.environ, ZARAZA_HARNESS=str(work), ZARAZA_OUT=str(out), PYTHONUTF8="1")
        subprocess.run([sys.executable, HERE / family / script, *args], env=env, cwd=out,
                       check=True, stdout=subprocess.DEVNULL)


def merge(work):
    recall, precision = {}, {}
    for path in sorted(work.glob("*/*.jsonl")):
        with path.open(encoding="utf-8") as stream:
            for row in map(json.loads, stream):
                if "text" in row:
                    row["pattern"] = f"{path.parent.name}/{row['pattern']}"
                    precision.setdefault(row["text"], row)
                elif row["variant"].strip("*") and row["word"] and row["variant"] != row["word"]:
                    row["technique"] = f"{path.parent.name}/{row['technique']}"
                    recall.setdefault(row["variant"], row)
    for conflict in recall.keys() & precision.keys():
        del recall[conflict], precision[conflict]
    path = work / "synthetic.jsonl.gz"
    with path.open("wb") as file, gzip.GzipFile(filename="", mode="wb", fileobj=file, mtime=0) as stream:
        for name, rows in (("recall", recall), ("precision", precision)):
            if not rows:
                raise ValueError(name)
            for row in rows.values():
                stream.write((json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n").encode())
            print(name, len(rows))
    manifest = OUT / "manifest.json"
    entries = json.loads(manifest.read_text(encoding="utf-8"))
    entries["synthetic"].update(rows=len(recall) + len(precision), sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    updated = work / manifest.name
    updated.write_text(json.dumps(entries, indent=2) + "\n", encoding="utf-8")
    path.replace(OUT / path.name)
    updated.replace(manifest)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUT) as work:
        generate(pathlib.Path(work))
        merge(pathlib.Path(work))


if __name__ == "__main__":
    main()
