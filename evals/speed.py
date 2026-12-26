import argparse
from timeit import repeat

if __package__:
    from . import sources
    from .cases import load_cases
    from .run import MODES, check_dictionary
else:
    import sources
    from cases import load_cases
    from run import MODES, check_dictionary


def benchmarks():
    cases = [text for text, _, _ in load_cases()]
    if not cases:
        raise ValueError("cases")
    cases *= max(1, 4096 // len(cases))
    yield "cases", cases, False
    yield "cases", cases, True
    for name in ("c4", "wikitext"):
        if (sources.DATA / "clean" / f"{name}.txt").is_file():
            yield name, sources.load_clean(name), False
    paths = [sources.DATA / "jigsaw" / name for name in ("train.csv", "test.csv", "test_labels.csv")]
    if all(path.is_file() for path in paths):
        yield "jigsaw", [text for text, _ in sources.load_jigsaw()], False
    paths = [sources.DATA / "conda" / f"{split}.csv" for split in ("train", "valid")]
    if all(path.is_file() for path in paths):
        yield "conda", [row["utterance"] for path in paths for row in sources.read_csv(path)], True


def throughput(detector, texts, single, repeats):
    def run():
        if single:
            for text in texts:
                detector.censor(text)
        else:
            detector.censor_batch(texts)

    units = len(texts) if single else sum(len(text.encode()) for text in texts) / 1e6
    run()
    return units / min(repeat(run, number=1, repeat=repeats))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--modes", nargs="+", choices=MODES, default=["default", "deobfuscate", "both"])
    parser.add_argument("--repeat", type=int, default=5)
    args = parser.parse_args()
    if args.repeat < 1:
        parser.error("--repeat >= 1")

    from zaraza import ProfaneDetector

    check_dictionary()
    detectors = {mode: ProfaneDetector(**MODES[mode]) for mode in args.modes}
    print("dataset\trows\tunit\t" + "\t".join(detectors))
    for name, texts, single in benchmarks():
        if not texts:
            raise ValueError(name)
        unit = "msgs/s" if single else "MB/s"
        rates = [throughput(d, texts, single, args.repeat) for d in detectors.values()]
        print(name, len(texts), unit, *(f"{rate:.1f}" for rate in rates), sep="\t", flush=True)


if __name__ == "__main__":
    main()
