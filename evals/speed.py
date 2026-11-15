"""Speed on one thread: MB/s of censor_batch on c4, wikitext and Jigsaw (best of 5), and messages per second
of censor() on CONDA chat lines one by one, per mode.

Usage: python evals/speed.py [--modes default deobfuscate both]
"""

import argparse
import time

import zaraza
from run import DATA, MODES, load_jigsaw, read_csv


def best(run, repeat=5):
    times = []
    for _ in range(repeat):
        start = time.perf_counter()
        run()
        times.append(time.perf_counter() - start)
    return min(times)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--modes", nargs="+", choices=list(MODES), default=["default", "deobfuscate", "both"])
    args = parser.parse_args()
    texts = {corpus: (DATA / "clean" / f"{corpus}.txt").read_text(encoding="utf-8").split("\n")[:-1] for corpus in ("c4", "wikitext")}
    texts["jigsaw"] = [text for text, _ in load_jigsaw()]
    chat = [r["utterance"] for split in ("train", "valid") for r in read_csv(DATA / "conda" / f"{split}.csv")]
    sizes = {name: sum(len(t.encode("utf-8")) for t in lines) / 1e6 for name, lines in texts.items()}
    print("| Mode | " + " | ".join(f"{name} MB/s" for name in texts) + " | CONDA msgs/s |")
    print("|---|" + "---|" * (len(texts) + 1))
    for mode in args.modes:
        detector = zaraza.ProfaneDetector(**MODES[mode])
        detector.set_num_interop_threads(1)  # one thread: compare work, not scheduling
        speeds = [sizes[name] / best(lambda: detector.censor_batch(lines)) for name, lines in texts.items()]
        messages = len(chat) / best(lambda: [detector.censor(text) for text in chat])
        print(f"| {mode} | " + " | ".join(f"{s:.1f}" for s in speeds) + f" | {messages:,.0f} |", flush=True)


if __name__ == "__main__":
    main()
