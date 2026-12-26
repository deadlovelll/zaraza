import argparse
import hashlib
import json
import os
import sys
from functools import partial
from pathlib import Path

if __package__:
    from . import diagnostics, metrics, quality, sources
    from .cases import load_cases
    from .contrast import load_contrast
    from .neutral import load_neutral
else:
    import diagnostics
    import metrics
    import quality
    import sources
    from cases import load_cases
    from contrast import load_contrast
    from neutral import load_neutral

ROOT = sources.ROOT
RESULTS = ROOT / "results"
BASELINE = ROOT / "baseline.json"
MODES = {
    "default": {},
    "deobfuscate": {"deobfuscate": True},
    "ambiguous": {"ambiguous": True},
    "both": {"deobfuscate": True, "ambiguous": True},
}
LABELLED = sources.LABELLED
HOLDOUT = (*LABELLED, "neutral", "contrast")
CHECKED = (metrics.evaluate, diagnostics.synthetic, diagnostics.toxic_spans)
VERSION = 2


class Detector:
    def __init__(self, mode):
        from zaraza import ProfaneDetector

        self.detector = ProfaneDetector(**MODES[mode], batch_threads=min(8, os.cpu_count() or 1))

    def censor(self, texts):
        outputs = []
        for start in range(0, len(texts), 4096):
            batch = texts[start:start + 4096]
            masked = self.detector.censor_batch(batch)
            if len(masked) != len(batch):
                raise ValueError("batch size")
            outputs.extend(masked)
        return outputs, [a != b for a, b in zip(texts, outputs)]


def check_dictionary():
    import zaraza

    source = ROOT.parent / "src/data/en/profanity_words"
    installed = Path(zaraza.__file__).parent / "faster_profanity_data/en"
    for path in source.glob("*.txt"):
        if path.read_text(encoding="utf-8") != (installed / path.name).read_text(encoding="utf-8"):
            raise ValueError(f"stale dictionary: {installed / path.name}")


def jobs():
    layers = {"cases": {
        "regression": (load_cases, metrics.evaluate),
        "neutral": (load_neutral, metrics.evaluate),
        "contrast": (load_contrast, metrics.evaluate),
    }, **diagnostics.jobs()}
    for dataset in LABELLED:
        for name in (dataset, dataset + "_dev"):
            layers["real"][name] = partial(sources.load_labelled, name), metrics.evaluate
    return layers


def fingerprint(items):
    digest = hashlib.sha256()
    for row in items:
        digest.update(json.dumps(row, default=sorted, sort_keys=True, ensure_ascii=False).encode())
        digest.update(b"\n")
    return digest.hexdigest()


def check_frozen(layers):
    expected = json.loads((ROOT / "frozen.json").read_text(encoding="utf-8"))
    for name in (*HOLDOUT, "regression"):
        rows = (sources.read_jsonl(ROOT / "labels" / f"{name}.jsonl") if name in LABELLED
                else layers["cases"][name][0]())
        if fingerprint(rows) != expected.get(name):
            raise ValueError(f"{name}: frozen data changed")


def headline(report):
    if "spans" in report:
        if report["counts"]["clean"] == report["counts"]["messages"]:
            return {
                "clean_flagged": report["counts"]["clean_flagged"],
                "clean_fp_10k": report["clean_flagged_per_10k"],
                "exact_pct": report["exact_messages_pct"],
            }
        return {
            **{name: report["spans"][name] for name in ("precision_pct", "recall_pct", "f1_pct")},
            "char_f1_pct": report["characters"]["f1_pct"],
            "exact_pct": report["exact_messages_pct"],
            "clean_fp_10k": report["clean_flagged_per_10k"],
            "overmasked_pct": report["positive_overmasked_pct"],
            "partial": report["counts"]["partial"],
            "unaligned": sum(report.get("unaligned", {}).values()),
        }
    values = {k: v for k, v in report.items() if not isinstance(v, dict)}
    if "by_spelling" in report:
        values.update({k: v for k, v in report["by_spelling"].items() if k != "counts"})
    for k in ("messages", "profane_spans", "profane_characters"):
        if k in report:
            for metric in ("precision_pct", "recall_pct", "f1_pct"):
                values[f"{k}_{metric}"] = report[k][metric]
    return values


def compare(before, now):
    if before.get("fingerprint") != now["fingerprint"]:
        return {}
    diff = {
        key: round(value - before["scores"][key], 2)
        for key, value in now["scores"].items()
        if value is not None and before["scores"].get(key) is not None
    }
    result = {"delta": diff}
    if "errors" in now and "errors" in before:
        a, b = set(before["errors"]), set(now["errors"])
        fixed, broken = len(a - b), len(b - a)
        n = fixed + broken
        term = tail = 1
        for k in range(1, min(fixed, broken) + 1):
            term = term * (n - k + 1) // k
            tail += term
        result.update(fixed=fixed, broken=broken, p=min(1.0, (2 * tail) / (1 << n)))
    return result


def write_json(path, data):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def print_scores(entry, scores, comparison):
    fields = [f"{k}={v}" for k, v in scores.items() if v is not None]
    fields.extend(f"delta_{k}={v:+g}" for k, v in comparison.get("delta", {}).items() if v)
    if "fixed" in comparison:
        fields.extend(f"{k}={comparison[k]}" for k in ("fixed", "broken"))
    print(entry, *fields, sep="\t", flush=True)


def run(args, layers):
    check = getattr(args, "check", False)
    failures = {}
    baseline = json.loads(BASELINE.read_text(encoding="utf-8")) if BASELINE.exists() else {}
    if baseline.get("version") != VERSION:
        baseline = {"version": VERSION, "datasets": {}}
    detectors = {name: Detector(name) for name in args.modes}
    results = {"version": VERSION, "modes": {name: {} for name in detectors}, "skipped": {}}
    done = set()
    for layer in args.only:
        for name, (load, evaluate) in layers[layer].items():
            if args.datasets and name not in args.datasets:
                continue
            if check and evaluate not in CHECKED:
                continue
            key = f"{layer}.{name}"
            try:
                items = load()
            except (FileNotFoundError, ModuleNotFoundError) as error:
                if isinstance(error, ModuleNotFoundError) and error.name != "pyarrow":
                    raise
                results["skipped"][key] = str(error)
                continue
            if not items or (name == "synthetic" and not all(items)):
                raise ValueError(f"{key}: empty")
            dataset_id = fingerprint(items)
            if name.endswith("_dev"):
                excluded = len(sources.indexed(ROOT / "labels" / f"{name}.jsonl")) - len(items)
            for mode, detector in detectors.items():
                report = evaluate(detector, items)
                if name.endswith("_dev"):
                    report["excluded_duplicates"] = excluded
                if report.get("unaligned") and (args.strict or check):
                    raise ValueError(f"{key}: {report['unaligned']}")
                scores = headline(report)
                if "excluded_duplicates" in report:
                    scores["excluded_duplicates"] = report["excluded_duplicates"]
                current = {"fingerprint": dataset_id, "scores": scores}
                errors = report.pop("_errors", None)
                if evaluate in CHECKED:
                    current["quality"] = quality.snapshot(report)
                if errors is not None and name not in HOLDOUT:
                    current["errors"] = errors
                    report["errors"] = errors
                entry = f"{mode}.{key}"
                old = baseline["datasets"].get(entry, {})
                comparison = compare(old, current)
                if check:
                    problems = quality.regressions(old, current)
                    if problems:
                        failures[entry] = problems
                        print(entry, *problems, sep="\t", file=sys.stderr)
                if comparison:
                    report["baseline"] = comparison
                results["modes"][mode].setdefault(layer, {})[name] = report
                if args.save_baseline:
                    baseline["datasets"][entry] = current
                print_scores(entry, scores, comparison)
                if getattr(args, "by_category", False):
                    for category, data in report.get("by_tag", {}).items():
                        print_scores(f"{entry}.{category}", {
                            "n": data["counts"]["messages"], **headline(data),
                        }, {})
                    families = report.get("by_family", {})
                    for family, count in families.get("counts", {}).items():
                        print_scores(f"{entry}.{family}", {
                            "n": count, "recall_pct": families[f"{family}_flagged_pct"],
                        }, {})
            done.add(name)
            del items

    if results["skipped"]:
        print("skipped", *results["skipped"], sep="\t", file=sys.stderr)
        if args.strict or args.datasets:
            for name, reason in results["skipped"].items():
                print(name, reason, sep="\t", file=sys.stderr)
    incomplete = not done or (args.datasets and set(args.datasets) - done) or (
        (args.strict or check) and results["skipped"]
    )
    if check:
        results["regressions"] = failures
    RESULTS.mkdir(exist_ok=True)
    write_json(RESULTS / "latest.json", results)
    print(RESULTS / "latest.json")
    if incomplete or failures:
        return 1
    if args.save_baseline:
        write_json(BASELINE, baseline)
    return 0


def main():
    layers = jobs()
    parser = argparse.ArgumentParser()
    parser.add_argument("--modes", nargs="+", choices=MODES, default=list(MODES))
    parser.add_argument("--only", nargs="+", choices=layers)
    parser.add_argument("--datasets", nargs="+", choices=sorted({n for group in layers.values() for n in group}))
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--by-category", action="store_true")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--save-baseline", action="store_true")
    action.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if not args.only and not args.datasets and not args.check:
        args.datasets = [*layers["cases"], *LABELLED, *(s + "_dev" for s in LABELLED), "toxic_spans", "synthetic"]
    args.only = args.only or list(layers)
    if args.check:
        available = {name for layer in args.only for name, (_, function) in layers[layer].items()
                     if function in CHECKED}
        if not available or set(args.datasets or ()) - available:
            parser.error("--check: " + " ".join(sorted(available)))
    if args.datasets and not set(args.datasets) <= {n for layer in args.only for n in layers[layer]}:
        parser.error("--datasets / --only")
    try:
        check_frozen(layers)
        check_dictionary()
        return run(args, layers)
    except (ValueError, OSError, ModuleNotFoundError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    sys.exit(main())
