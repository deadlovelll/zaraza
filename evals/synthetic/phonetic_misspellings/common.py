# Recovered from the 2026-10-30 fuzzing round; paths come from evals/synthetic/build.py.
import os

HARNESS = os.environ["ZARAZA_HARNESS"]


def read_lines(path):
    with open(path, encoding="utf-8") as source:
        return [line.strip() for line in source if line.strip()]


def dictionary_words():
    return set(read_lines(os.path.join(HARNESS, "words.txt")))


def top_words():
    return read_lines(os.path.join(HARNESS, "top_words.txt"))
