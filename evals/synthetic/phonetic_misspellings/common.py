# Recovered from the 2026-10-30 fuzzing round; paths come from evals/synthetic/build.py.
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
HARNESS = os.environ["ZARAZA_HARNESS"]
DATA = os.path.join(os.environ["ZARAZA_WORDS"], "profanity_words")
CATEGORIES = os.path.join(os.environ["ZARAZA_WORDS"], "categories")


def read_lines(path):
    with open(path, encoding="utf-8") as source:
        return [line.strip() for line in source if line.strip()]


def dictionary_words():
    return set(read_lines(os.path.join(HARNESS, "words.txt")))


def top_words():
    return read_lines(os.path.join(HARNESS, "top_words.txt"))


def full_dictionary():
    return set(read_lines(os.path.join(DATA, "profanity_wordslist.txt")))


def ambiguous_words():
    return set(read_lines(os.path.join(DATA, "ambiguous_wordslist.txt")))


def english_words():
    return {w.lower() for w in read_lines(os.path.join(HARNESS, "web2"))}


def proper_names():
    return {w.lower() for w in read_lines(os.path.join(HARNESS, "propernames"))}


SAFE_STEMS = re.compile(
    r"fuck|shit|bitch|ass|arse|cunt|whore|slut|piss|twat|wank|cock|dick|puss|damn|dammit|bollock|douche"
    r"|jizz|porn|boob|titt|turd|dildo|clit|bastard|prick|wtf|stfu|gtfo|omfg|lmfao|schmuck|butthole|scumbag"
)


def hate_stems():
    stems = set()
    for line in read_lines(os.path.join(CATEGORIES, "hate.txt")):
        if " " not in line and len(line) >= 4:
            stems.add(line.lower())
    return stems


_HATE = None


def displayable(word):
    global _HATE
    if _HATE is None:
        _HATE = hate_stems()
    if not SAFE_STEMS.search(word) or "tard" in word or "fag" in word or "homo" in word or "pie" in word:
        return False
    return not any(stem in word for stem in _HATE)
