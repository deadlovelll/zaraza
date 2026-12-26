import csv
import io
import json
from itertools import islice
from zipfile import ZipFile

if __package__:
    from . import sources
    from .cases import load_cases
    from .metrics import censored_positions
    from .run import MODES, Detector, check_dictionary
else:
    import sources
    from cases import load_cases
    from metrics import censored_positions
    from run import MODES, Detector, check_dictionary

MODE_PAIRS = (("default", "deobfuscate"), ("default", "ambiguous"), ("deobfuscate", "both"), ("ambiguous", "both"))
UNCHANGED = frozenset()


def batches(items):
    iterator = iter(items)
    while batch := list(islice(iterator, 2048)):
        yield batch


def texts():
    yield "cases", lambda: (text for text, _, _ in load_cases())
    yield "jigsaw", lambda: (row["comment_text"] for row in sources.read_csv(sources.DATA / "jigsaw" / "train.csv"))
    yield "conda", lambda: (" ".join(t).replace("[SEPA]", "\n") for t, _ in sources.load_conda())
    for name, load in (("hatexplain", sources.load_hatexplain), ("davidson", sources.load_davidson), ("olid", sources.load_olid)):
        yield name, lambda load=load: (text for _, _, text in load())
    yield "hatecheck", lambda: (row["test_case"] for row in sources.load_hatecheck())
    yield "mhs", lambda: (text for text, _, _ in sources.load_mhs())
    for name in ("gutenberg", "wikitext", "c4", "cc_news"):
        yield name, lambda name=name: sources.load_clean(name)


def dictionary(name):
    folder = sources.DATA / "dict"
    if name in ("web2", "propernames"):
        with (folder / name).open(encoding="utf-8") as file:
            for line in file:
                yield from line.split()
    elif name == "surnames":
        with ZipFile(folder / "surnames.zip") as archive, archive.open("Names_2010Census.csv") as raw:
            for row in csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8")):
                if row["name"].isalpha():
                    yield row["name"].title()
    elif name == "places":
        with ZipFile(folder / "places.zip") as archive, archive.open("cities1000.txt") as raw:
            for line in io.TextIOWrapper(raw, encoding="utf-8"):
                yield line.rstrip("\r\n").split("\t")[2]


def record(report, rule, *values):
    failures = report.setdefault(rule, {"count": 0, "examples": []})
    failures["count"] += 1
    if len(failures["examples"]) < 25:
        at = next((i for i, chars in enumerate(zip(*values)) if len(set(chars)) > 1), min(map(len, values)))
        failures["examples"].append([s[max(0, at - 80):at + 120] for s in values])


def check(detectors, batch, report):
    outputs = {mode: d.censor_batch(batch) for mode, d in detectors.items()}
    hidden = {}
    for mode, detector in detectors.items():
        out = outputs[mode]
        again = detector.censor_batch(out)
        if len(out) != len(batch) or len(again) != len(batch):
            raise ValueError(mode)
        hidden[mode] = []
        for i, (text, result) in enumerate(zip(batch, out)):
            try:
                changed = censored_positions(text, result) if text != result else UNCHANGED
            except ValueError:
                record(report, f"{mode}.non_mask_change", text, result)
                changed = UNCHANGED
            hidden[mode].append(changed)
            if result != again[i]:
                record(report, f"{mode}.second_pass", text, result, again[i])
            if len(batch) <= 100 or i % 50 == 0:
                alone = detector.censor(text)
                if alone != result:
                    record(report, f"{mode}.batch", text, result, alone)
                if detector.contains_profanity(text) != (result != text):
                    record(report, f"{mode}.contains", text, result)

    for small, big in MODE_PAIRS:
        for i, (a, b) in enumerate(zip(hidden[small], hidden[big])):
            if not a <= b:
                record(report, f"{small}.lost_in.{big}", batch[i], outputs[small][i], outputs[big][i])

    for mode in ("default", "ambiguous"):
        indices = [i for i, text in enumerate(batch) if text.isascii() and hidden[mode][i]]
        for case in (str.lower, str.upper):
            inputs = [case(batch[i]) for i in indices]
            for i, text, result in zip(indices, inputs, detectors[mode].censor_batch(inputs)):
                if not hidden[mode][i] <= censored_positions(text, result):
                    record(report, f"{mode}.{case.__name__}", batch[i], outputs[mode][i], result)


def main():
    check_dictionary()
    detectors = {mode: Detector(mode).detector for mode in MODES}
    report = {"texts": {}, "modes": {}, "names": {}, "skipped": []}
    for name, load in texts():
        count = 0
        try:
            for batch in batches(load()):
                check(detectors, batch, report["modes"])
                count += len(batch)
        except FileNotFoundError:
            if name == "cases" or count:
                raise
            report["skipped"].append(name)
            continue
        report["texts"][name] = count
        print(name, count, sep="\t", flush=True)

    for name in ("web2", "propernames", "surnames", "places"):
        hits = {mode: set() for mode in detectors}
        count = 0
        try:
            for batch in batches(dictionary(name)):
                count += len(batch)
                for mode, detector in detectors.items():
                    hits[mode].update(t for t, out in zip(batch, detector.censor_batch(batch)) if t != out)
        except FileNotFoundError:
            report["skipped"].append(name)
            continue
        report["names"][name] = {"total": count, "hidden": {k: sorted(v) for k, v in hits.items()}}
        print(name, count, *(f"{k}={len(v)}" for k, v in hits.items()), sep="\t")

    for rule, failures in sorted(report["modes"].items()):
        print(rule, failures["count"], sep="\t")
    path = sources.DATA.parent / "results" / "selfcheck.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(path)


if __name__ == "__main__":
    main()
