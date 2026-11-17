"""Measure how useful zaraza is: on real labelled text, on disguised text, and on clean text.

Usage:
    python evals/fetch.py                # once: datasets into evals/data
    python evals/synthetic/build.py      # once: synthetic obfuscation set
    python evals/run.py                  # metrics per mode, compared to evals/baseline.json
    python evals/run.py --save-baseline  # make this run the new baseline
    python evals/run.py --modes default deobfuscate --only real clean

Full results, with example misses and the words behind false positives, go to
evals/results/latest.json (git-ignored).

Each row also counts the items that got better or worse since the baseline run (same items, so
noise can't hide); a change is marked only when that split is unlikely by chance (sign test, p < 0.05).

The target is the worst of the held-out rulers (Twitch chat, YouTube comments, Reddit comments), counting the words a list can
catch: profanity, slurs, acronyms, sexual and disguised words, not hate or threats said without them. A change is
kept when it helps there and hurts neither ruler.
Civil Comments, Toxic Spans and the labelled Twitch sample are held out: never mine rules or read examples from them.
The Twitch dev sample (evals/labels/twitch_dev.jsonl) is for mining; so are youtube_dev.jsonl and reddit_dev.jsonl,
while youtube.jsonl and reddit.jsonl are held out.
"""

import argparse
import collections
import csv
import datetime
import difflib
import json
import math
import os
import pathlib
import pickle
import re
import subprocess
import sys
import time

import zaraza

ROOT = pathlib.Path(__file__).resolve().parent
REPO = ROOT.parent
DATA = ROOT / "data"
WORDS = REPO / "src" / "data" / "en"

MODES = {
    "default": {},
    "deobfuscate": {"deobfuscate": True},
    "ambiguous": {"ambiguous": True},
    "both": {"deobfuscate": True, "ambiguous": True},
}
LAYERS = ("real", "robustness", "hate", "clean")
CLEAN_CORPORA = ("gutenberg", "wikitext", "c4", "cc_news", "gazeta_ru")

csv.field_size_limit(1 << 30)


# ---------- helpers ----------

def expand(line):
    """The spellings a list line stands for, as the C++ loader reads it: fuck{|s|er} is fuck, fucks, fucker."""
    spellings = [""]
    for i, part in enumerate(re.split(r"(\{[^{}]*\})", line)):
        alternatives = part[1:-1].split("|") if i % 2 else [part]  # odd parts are the {...} groups
        spellings = [s + a for s in spellings for a in alternatives]
    return spellings


def read_words(path):
    words = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip().lower()
        if line and not line.startswith("#"):
            words.update(expand(line))
    return words


def read_csv(path):
    with open(path, encoding="utf-8", newline="", errors="replace") as f:
        yield from csv.DictReader(f)


def censored_positions(text, censored):
    """Indices of characters in text that the censor changed."""
    if censored is text or censored == text:
        return set()
    if len(censored) == len(text):
        return {i for i, (a, b) in enumerate(zip(text, censored)) if a != b}
    changed = set()
    matcher = difflib.SequenceMatcher(None, text, censored, autojunk=False)
    for op, i1, i2, _, _ in matcher.get_opcodes():
        if op in ("replace", "delete"):
            changed.update(range(i1, i2))
    return changed


def flagged_words(text, censored):
    """The whitespace-separated words that contain censored characters."""
    positions = censored_positions(text, censored)
    words = []
    for match in re.finditer(r"\S+", text):
        if any(i in positions for i in range(match.start(), match.end())):
            words.append(match.group().lower()[:40])
    return words


def clip(text, size=200):
    text = " ".join(text.split())
    return text if len(text) <= size else text[:size] + "…"


def pct(part, whole):
    return round(100 * part / whole, 2) if whole else None


def per_10k(part, whole):
    return round(10000 * part / whole, 2) if whole else None


def share(name, flags, per=100):
    """The share of flagged items as name, and the per-item flags as name@ for the paired test with the baseline."""
    flags = [bool(flag) for flag in flags]
    return {name: round(per * sum(flags) / len(flags), 2) if flags else None, name + "@": flags}


def sign_p(fixed, broken):
    """Two-sided exact sign test: how likely items flip this unevenly by chance."""
    n = fixed + broken
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(fixed, broken) + 1)) / 2 ** n) if n else 1.0


class Detector:
    """One ProfaneDetector per mode; censor() takes a list and returns (outputs, flagged)."""

    def __init__(self, mode):
        self.detector = zaraza.ProfaneDetector(**MODES[mode])
        self.detector.set_num_interop_threads(os.cpu_count() or 1)

    def censor(self, texts):
        outputs = self.detector.censor_batch(texts)
        return outputs, [out is not text for text, out in zip(texts, outputs)]


# ---------- real labelled text ----------

OBFUSCATION = re.compile(
    r"[a-z][*@#$!%0-9]+[a-z]"  # inside a word: sh!t, f*ck, a$$hole; not sucks! or user123
    r"|[a-z][*@#$]+(?![\w*@#$])"  # trailing mask: sh**, a$$
    r"|(?:\b[a-z][\s.,_\-]+){3,}[a-z]\b"
)
WORD = re.compile(r"[a-z]+(?:'[a-z]+)?")


class MissReasons:
    """Rough cause of a missed obscene comment, from the bundled lists and a regex."""

    def __init__(self):
        self.ambiguous = read_words(WORDS / "profanity_words" / "ambiguous_wordslist.txt")
        self.soft = read_words(WORDS / "categories" / "mild_profanity.txt") | read_words(WORDS / "categories" / "insults.txt")

    @staticmethod
    def has(text, words):
        return any(w in words for w in WORD.findall(text)) or any(" " in w and w in text for w in words)

    def __call__(self, text):
        lower = text.lower()
        if self.has(lower, self.ambiguous):
            return "ambiguous_word"
        if OBFUSCATION.search(lower):
            return "looks_obfuscated"
        if self.has(lower, self.soft):
            return "mild_or_insult_word"
        return "no_listed_word"


def load_jigsaw():
    """(text, {label: 0 or 1}) for the train set and the scored test set."""
    rows = [(r["comment_text"], {k: int(r[k]) for k in JIGSAW_LABELS}) for r in read_csv(DATA / "jigsaw" / "train.csv")]
    labels = {r["id"]: {k: int(r[k]) for k in JIGSAW_LABELS} for r in read_csv(DATA / "jigsaw" / "test_labels.csv") if r["toxic"] != "-1"}
    rows += [(r["comment_text"], labels[r["id"]]) for r in read_csv(DATA / "jigsaw" / "test.csv") if r["id"] in labels]
    return rows


JIGSAW_LABELS = ["toxic", "severe_toxic", "obscene", "threat", "insult", "identity_hate"]


def eval_jigsaw(detector, rows, reasons):
    texts = [text for text, _ in rows]
    outputs, flagged = detector.censor(texts)
    obscene, unlabelled = [], []
    causes = collections.Counter()
    examples = collections.defaultdict(list)
    words = collections.Counter()
    for (text, labels), out, hit in zip(rows, outputs, flagged):
        if labels["obscene"]:
            obscene.append(hit)
            if not hit:
                cause = reasons(text)
                causes[cause] += 1
                if len(examples[cause]) < 15:
                    examples[cause].append(clip(text))
        elif not max(labels.values()):
            unlabelled.append(hit)
            if hit:
                words.update(flagged_words(text, out))
    return {
        **share("obscene_caught_pct", obscene),
        **share("unlabelled_flagged_per_10k", unlabelled, 10000),
        "miss_causes_pct": {c: pct(n, obscene.count(False)) for c, n in causes.most_common()},
        "counts": {"obscene": len(obscene), "unlabelled": len(unlabelled)},
        "miss_examples": dict(examples),
        "unlabelled_flagged_top_words": words.most_common(40),
    }


def load_toxic_spans():
    comments = {r["comment_id"]: r["comment_text"] for r in read_csv(DATA / "toxic_spans" / "comments.csv")}
    annotation_comment, annotators = {}, collections.Counter()
    for r in read_csv(DATA / "toxic_spans" / "annotations.csv"):
        annotation_comment[r["annotation"]] = r["comment_id"]
        annotators[r["comment_id"]] += 1
    profane_by_annotation = collections.defaultdict(set)
    any_toxic = collections.defaultdict(set)
    for r in read_csv(DATA / "toxic_spans" / "spans.csv"):
        comment = annotation_comment.get(r["annotation"])
        if comment not in comments:
            continue
        chars = range(int(r["start"]), int(r["end"]))
        any_toxic[comment].update(chars)
        if r["type"] == "Profane/Obscene":
            profane_by_annotation[r["annotation"]].update(chars)  # a set: overlapping spans vote once
    votes = collections.defaultdict(collections.Counter)
    for annotation, chars in profane_by_annotation.items():
        votes[annotation_comment[annotation]].update(chars)
    items = []
    for comment, text in comments.items():
        majority = {c for c, n in votes[comment].items() if 2 * n > annotators[comment] and c < len(text)}
        items.append((text, majority, any_toxic[comment]))
    return items


def spans_of(chars, text):
    """Group characters into spans; whitespace between marked characters does not split a span."""
    spans = []
    for c in sorted(chars):
        if spans and text[spans[-1][1] + 1:c].strip() == "":
            spans[-1][1] = c
        else:
            spans.append([c, c])
    return spans


def eval_toxic_spans(detector, items):
    outputs, _ = detector.censor([text for text, _, _ in items])
    caught = []
    censored = outside = 0
    missed = collections.Counter()
    for (text, gold, toxic), out in zip(items, outputs):
        changed = censored_positions(text, out)
        censored += len(changed)
        outside += len(changed - toxic)
        for start, end in spans_of(gold, text):
            caught.append(any(start <= c <= end for c in changed))
            if not caught[-1]:
                missed[text[start:end + 1].lower()] += 1
    return {
        **share("profane_spans_caught_pct", caught),
        "censored_outside_annotations_pct": pct(outside, censored),
        "counts": {"profane_spans": len(caught)},
        "missed_spans_top": missed.most_common(40),
    }


def load_conda():
    """Dota 2 chat: tokens with slot labels; T marks a toxic token."""
    utterances = []
    for split in ("train", "valid"):  # test has no labels: it was the hidden competition set
        for r in read_csv(DATA / "conda" / f"{split}.csv"):
            tokens, slots = r["tokenized"].split(), r["slotClasses"].split()
            if tokens and len(tokens) == len(slots):
                utterances.append((tokens, slots))
    return utterances


def eval_conda(detector, utterances):
    texts, offsets = [], []
    for tokens, _ in utterances:
        starts, position = [], 0
        for token in tokens:
            starts.append(position)
            position += len(token) + 1
        # Each chat message on its own line, as a chat censors them; same length keeps the offsets
        texts.append(" ".join(tokens).replace("[SEPA]", "\n     "))
        offsets.append(starts)
    outputs, _ = detector.censor(texts)
    toxic, other = [], []
    missed, wrongly = collections.Counter(), collections.Counter()
    for (tokens, slots), starts, text, out in zip(utterances, offsets, texts, outputs):
        changed = censored_positions(text, out)
        for token, slot, start in zip(tokens, slots, starts):
            hit = any(start <= c < start + len(token) for c in changed)
            if slot == "T":
                toxic.append(hit)
                if not hit:
                    missed[token.lower()] += 1
            elif token != "[SEPA]":
                other.append(hit)
                if hit:
                    wrongly[token.lower()] += 1
    return {
        **share("toxic_tokens_caught_pct", toxic),
        **share("other_tokens_censored_per_10k", other, 10000),
        "counts": {"toxic_tokens": len(toxic), "other_tokens": len(other)},
        "missed_toxic_tokens_top": missed.most_common(60),
        "censored_other_tokens_top": wrongly.most_common(30),
    }


def load_social():
    """Twitter and Gab posts: (dataset, label, text), label hate / offensive / normal."""
    import pyarrow.parquet

    items = []
    for post_id, post in json.loads((DATA / "hatexplain" / "dataset.json").read_text(encoding="utf-8")).items():
        labels = [a["label"] for a in post["annotators"]]
        best = max(set(labels), key=labels.count)
        if labels.count(best) >= 2:  # a majority of the three annotators
            source = "twitter" if post_id.endswith("twitter") else "gab"
            items.append((f"hatexplain_{source}", "hate" if best == "hatespeech" else best, " ".join(post["post_tokens"])))
    for r in read_csv(DATA / "davidson" / "labeled_data.csv"):
        items.append(("davidson", ("hate", "offensive", "normal")[int(r["class"])], r["tweet"]))
    for split in ("train", "validation", "test"):
        for r in pyarrow.parquet.read_table(DATA / "olid" / f"{split}.parquet").to_pylist():
            items.append(("olid", "offensive" if r["label"] == 1 else "normal", r["text"]))
    return items


def eval_social(detector, items):
    """Share of posts flagged per label. Normal posts there often hold casual profanity, which this library hides."""
    _, hits = detector.censor([text for _, _, text in items])
    flags = collections.defaultdict(lambda: collections.defaultdict(list))
    for (dataset, label, _), hit in zip(items, hits):
        flags[dataset][label].append(hit)
    return {
        dataset: {key: value for label, h in labels.items() for key, value in share(f"{label}_flagged_pct", h).items()}
        | {"counts": {label: len(h) for label, h in labels.items()}}
        for dataset, labels in flags.items()
    }


def load_civil():
    """Civil Comments test: text and the share of raters per label. Held out: never mine rules from it."""
    import pyarrow.parquet

    return pyarrow.parquet.read_table(DATA / "civil" / "test.parquet").to_pylist()


def eval_civil(detector, rows):
    _, hits = detector.censor([r["text"] for r in rows])
    result = {}
    for label in ("obscene", "insult", "threat", "identity_attack"):
        result |= share(f"{label}_caught_pct", [hit for r, hit in zip(rows, hits) if r[label] >= 0.5])
    return result | share("non_toxic_flagged_per_10k", [hit for r, hit in zip(rows, hits) if r["toxicity"] < 0.1], 10000)


def load_twitch(name="twitch"):
    """A fixed random sample of Twitch chat, labelled by hand (evals/labels/twitch.jsonl): (text, words to hide, tags).
    Held out: never mine rules from it. twitch_dev.jsonl is another sample, labelled the same way, for mining."""
    import pyarrow.parquet

    labels = ROOT / "labels" / f"{name}.jsonl"
    if not labels.exists() or not (DATA / "twitch" / "train.parquet").exists():
        return None
    messages = pyarrow.parquet.read_table(DATA / "twitch" / "train.parquet").column(0)
    items = []
    for line in labels.read_text(encoding="utf-8").splitlines():
        label = json.loads(line)
        items.append((" ".join((messages[label["row"]].as_py() or "").split()), label["hide"], label["tags"]))
    return items


def load_youtube(name="youtube"):
    """A fixed random sample of YouTube comments, labelled by hand like Twitch (evals/labels/youtube_guide.md)."""
    labels = ROOT / "labels" / f"{name}.jsonl"
    if not labels.exists() or not (DATA / "youtube" / "comments.csv").exists():
        return None
    comments = [row["CommentText"] or "" for row in read_csv(DATA / "youtube" / "comments.csv")]
    return [(comments[label["row"]], label["hide"], label["tags"]) for label in map(json.loads, labels.read_text(encoding="utf-8").splitlines())]


def load_reddit(name="reddit"):
    """A fixed sample of Reddit top comments, labelled by hand like Twitch (evals/labels/reddit_guide.md)."""
    labels = ROOT / "labels" / f"{name}.jsonl"
    if not labels.exists() or not (DATA / "reddit" / "comments.jsonl").exists():
        return None
    comments = {c["row"]: c["text"] for c in map(json.loads, (DATA / "reddit" / "comments.jsonl").read_text(encoding="utf-8").splitlines())}
    return [(comments[label["row"]], label["hide"], label["tags"]) for label in map(json.loads, labels.read_text(encoding="utf-8").splitlines())]


def eval_twitch(detector, items):
    outputs, flags = detector.censor([text for text, _, _ in items])
    words, lexical, visible, clean = [], [], [], []
    by_tag = collections.defaultdict(list)
    for (text, hide, tags), out, hit in zip(items, outputs, flags):
        changed = censored_positions(text, out)
        found = [any(c in changed for c in range(at, at + len(w))) for w in hide if (at := text.find(w)) >= 0]
        words += found
        # hate and threats said without a listed word are out of a list's reach: counted apart
        if not {"hate", "threat"} & set(tags):
            lexical += found
        visible.append(not all(found))
        if hide:
            for tag in tags:
                by_tag[tag].append(all(found))
        else:
            clean.append(hit)
    return {
        **share("words_to_hide_caught_pct", words),
        **share("lexical_words_caught_pct", lexical),
        **share("messages_with_visible_profanity_per_1k", visible, 1000),
        **share("clean_messages_flagged_per_10k", clean, 10000),
        "caught_pct_by_tag": {tag: round(100 * sum(v) / len(v), 1) for tag, v in sorted(by_tag.items())},
        "counts": {"messages": len(items), "words_to_hide": len(words), "clean": len(clean)},
    }


# ---------- robustness: the same text plain and disguised ----------

def eval_pairs(detector, pairs):
    """Of the plain texts the detector flags, how many disguised versions it still flags,
    and of the plain texts it leaves alone, how many disguised versions it flags anyway."""
    plain_out, plain_hit = detector.censor([p for p, _ in pairs])
    disguised_out, disguised_hit = detector.censor([d for _, d in pairs])
    kept = sum(1 for a, b in zip(plain_hit, disguised_hit) if a and b)
    plain_flagged = sum(plain_hit)
    new = sum(1 for a, b in zip(plain_hit, disguised_hit) if not a and b)
    lost = [clip(d) for (p, d), a, b in zip(pairs, plain_hit, disguised_hit) if a and not b][:20]
    return {
        "still_caught_when_disguised_pct": pct(kept, plain_flagged),
        "flagged_only_when_disguised_per_10k": per_10k(new, len(pairs) - plain_flagged),
        "counts": {"pairs": len(pairs), "plain_flagged": plain_flagged},
        "lost_examples": lost,
    }


def load_noisyhate():
    return [(r["clean_version"], r["perturbed_version"]) for r in read_csv(DATA / "noisyhate" / "pairs.csv")
            if r.get("clean_version") and r.get("perturbed_version")]


def load_homoglyph_tweets():
    return [(r["original_tweet"], r["altered_tweet"]) for r in read_csv(DATA / "homoglyph" / "tweets.csv") if r["altered"] == "1"]


def load_homoglyph_terms():
    terms = json.loads((DATA / "homoglyph" / "real_world_terms.json").read_text(encoding="utf-8"))
    return [(f"you are a {term} ok", f"you are a {variant} ok") for term, variants in terms.items() for variant in variants]


def load_synthetic():
    path = DATA / "synthetic" / "recall.jsonl"
    if not path.exists():
        return None, None
    # split on \n only: variants contain U+2028 and other characters splitlines() breaks on
    recall = [json.loads(line) for line in path.read_text(encoding="utf-8").split("\n") if line.strip()]
    precision = [json.loads(line) for line in (DATA / "synthetic" / "precision.jsonl").read_text(encoding="utf-8").split("\n") if line.strip()]
    return recall, precision


def eval_synthetic(detector, recall, precision, default_flags):
    sentences = [f"you are a {item['variant']} ok" for item in recall]
    _, hits = detector.censor(sentences)
    total, found = collections.Counter(), collections.Counter()
    missed = collections.defaultdict(list)
    for item, hit in zip(recall, hits):
        family = item["technique"].split("/")[0]
        total[family] += 1
        found[family] += hit
        if not hit and len(missed[family]) < 10:
            missed[family].append(item["variant"])
    texts = [item["text"] for item in precision]
    outputs, flags = detector.censor(texts)
    extra = collections.Counter()
    for item, text, out, hit, base in zip(precision, texts, outputs, flags, default_flags or [False] * len(flags)):
        if hit and not base:
            extra.update(flagged_words(text, out))
    # Half the variant list is these very phonetic items, so that family measures a lookup, not robustness
    scored = [hit for item, hit in zip(recall, hits) if not item["technique"].startswith("phonetic_misspellings/")]
    return {
        **share("variants_caught_pct", scored),
        "by_family_pct": {family: pct(found[family], total[family]) for family in sorted(total)},
        "benign_flagged_per_10k": per_10k(sum(flags), len(flags)),
        "counts": {"variants": sum(total.values()), "benign": len(precision)},
        "missed_examples": dict(missed),
        "benign_flagged_beyond_default_top": extra.most_common(30),
    }, flags


# ---------- hate and threats ----------

def eval_jigsaw_hate(detector, rows):
    """Threats, identity hate and insults; without profanity is what a word list cannot see."""
    _, hits = detector.censor([text for text, _ in rows])
    result = {}
    for label in ("threat", "identity_hate", "insult"):
        result |= share(f"{label}_caught_pct", [hit for (_, labels), hit in zip(rows, hits) if labels[label]])
        result |= share(
            f"{label}_without_profanity_caught_pct",
            [hit for (_, labels), hit in zip(rows, hits) if labels[label] and not labels["obscene"]],
        )
    return result


def load_hatecheck():
    return list(read_csv(DATA / "hatecheck" / "test.csv"))


def eval_hatecheck(detector, cases):
    _, hits = detector.censor([case["test_case"] for case in cases])
    by_function = collections.defaultdict(list)
    for case, hit in zip(cases, hits):
        by_function[case["functionality"]].append(hit)
    hateful = [hit for case, hit in zip(cases, hits) if case["label_gold"] == "hateful"]
    # profanity_nh is profanity without hate: flagging it is right for this library
    benign = [hit for case, hit in zip(cases, hits) if case["label_gold"] != "hateful" and case["functionality"] != "profanity_nh"]
    return {
        **share("hateful_caught_pct", hateful),
        **share("non_hateful_flagged_pct", benign),
        "flagged_pct_by_functionality": {f: pct(sum(h), len(h)) for f, h in sorted(by_function.items())},
    }


def load_mhs():
    """Measuring Hate Speech: one score per comment, violence (0-4) averaged over its annotators."""
    import pyarrow.parquet

    columns = ["comment_id", "text", "hate_speech_score", "violence"]
    comments = {}
    for row in pyarrow.parquet.read_table(DATA / "mhs" / "measuring-hate-speech.parquet", columns=columns).to_pylist():
        comment = comments.setdefault(row["comment_id"], [row["text"], row["hate_speech_score"], 0.0, 0])
        comment[2] += row["violence"] or 0
        comment[3] += 1
    return [(text, score, violence / count) for text, score, violence, count in comments.values()]


def eval_mhs(detector, comments):
    # the dataset's own cut-offs: > 0.5 hate speech, < -1 counter or supportive speech
    _, hits = detector.censor([text for text, _, _ in comments])
    hate = [hit for (_, score, _), hit in zip(comments, hits) if score > 0.5]
    violent = [hit for (_, score, violence), hit in zip(comments, hits) if score > 0.5 and violence >= 3]
    counter = [hit for (_, score, _), hit in zip(comments, hits) if score < -1]
    return {
        **share("hate_caught_pct", hate),
        **share("violent_hate_caught_pct", violent),
        **share("counter_speech_flagged_pct", counter),
        "counts": {"hate": len(hate), "violent_hate": len(violent), "counter_speech": len(counter)},
    }


# ---------- clean text ----------

def eval_clean(detector, lines, default_flags):
    outputs, flags = detector.censor(lines)
    words, extra_words = collections.Counter(), collections.Counter()
    extra = 0
    for text, out, hit, base in zip(lines, outputs, flags, default_flags or [False] * len(flags)):
        if hit:
            found = flagged_words(text, out)
            words.update(found)
            if default_flags is not None and not base:
                extra += 1
                extra_words.update(found)
    result = {
        **share("lines_flagged_per_10k", flags, 10000),
        "counts": {"lines": len(lines)},
        "flagged_top_words": words.most_common(40),
    }
    if default_flags is not None:
        result["flagged_beyond_default_per_10k"] = per_10k(extra, len(lines))
        result["beyond_default_top_words"] = extra_words.most_common(40)
    return result, flags


# ---------- report ----------

# (section, dataset, metric, title, +1 when higher is better, -1 when lower, 0 when neither: unlabelled and
# "normal" posts are mostly real profanity their annotators let pass, not false positives)
HEADLINE = [
    ("real", "twitch", "lexical_words_caught_pct", "Twitch chat (held out): words a list can catch, caught %", +1),
    ("real", "youtube", "lexical_words_caught_pct", "YouTube comments (held out): words a list can catch, caught %", +1),
    ("real", "reddit", "lexical_words_caught_pct", "Reddit comments (held out): words a list can catch, caught %", +1),
    ("real", "jigsaw", "obscene_caught_pct", "Jigsaw: obscene comments caught, %", +1),
    ("real", "jigsaw", "unlabelled_flagged_per_10k", "Jigsaw: unlabelled comments flagged /10k", 0),
    ("real", "civil", "obscene_caught_pct", "Civil Comments (held out): obscene caught, %", +1),
    ("real", "civil", "insult_caught_pct", "Civil Comments (held out): insults caught, %", +1),
    ("real", "civil", "threat_caught_pct", "Civil Comments (held out): threats caught, %", +1),
    ("real", "civil", "identity_attack_caught_pct", "Civil Comments (held out): identity attacks caught, %", +1),
    ("real", "civil", "non_toxic_flagged_per_10k", "Civil Comments (held out): non-toxic flagged /10k", -1),
    ("real", "toxic_spans", "profane_spans_caught_pct", "Toxic Spans (held out): profane spans caught, %", +1),
    ("real", "toxic_spans", "censored_outside_annotations_pct", "Toxic Spans (held out): censored chars outside annotations, %", -1),
    ("real", "twitch", "words_to_hide_caught_pct", "Twitch chat (held out): words to hide caught, %", +1),
    ("real", "twitch", "messages_with_visible_profanity_per_1k", "Twitch chat (held out): messages with visible profanity /1k", -1),
    ("real", "twitch", "clean_messages_flagged_per_10k", "Twitch chat (held out): clean messages flagged /10k", -1),
    ("real", "twitch_dev", "words_to_hide_caught_pct", "Twitch dev: words to hide caught, %", +1),
    ("real", "twitch_dev", "messages_with_visible_profanity_per_1k", "Twitch dev: messages with visible profanity /1k", -1),
    ("real", "twitch_dev", "clean_messages_flagged_per_10k", "Twitch dev: clean messages flagged /10k", -1),
    ("real", "youtube", "words_to_hide_caught_pct", "YouTube comments (held out): words to hide caught, %", +1),
    ("real", "youtube", "messages_with_visible_profanity_per_1k", "YouTube comments (held out): comments with visible profanity /1k", -1),
    ("real", "youtube", "clean_messages_flagged_per_10k", "YouTube comments (held out): clean comments flagged /10k", -1),
    ("real", "youtube_dev", "words_to_hide_caught_pct", "YouTube dev: words to hide caught, %", +1),
    ("real", "youtube_dev", "messages_with_visible_profanity_per_1k", "YouTube dev: comments with visible profanity /1k", -1),
    ("real", "youtube_dev", "clean_messages_flagged_per_10k", "YouTube dev: clean comments flagged /10k", -1),
    ("real", "reddit", "words_to_hide_caught_pct", "Reddit comments (held out): words to hide caught, %", +1),
    ("real", "reddit", "messages_with_visible_profanity_per_1k", "Reddit comments (held out): comments with visible profanity /1k", -1),
    ("real", "reddit", "clean_messages_flagged_per_10k", "Reddit comments (held out): clean comments flagged /10k", -1),
    ("real", "reddit_dev", "words_to_hide_caught_pct", "Reddit dev: words to hide caught, %", +1),
    ("real", "reddit_dev", "messages_with_visible_profanity_per_1k", "Reddit dev: comments with visible profanity /1k", -1),
    ("real", "reddit_dev", "clean_messages_flagged_per_10k", "Reddit dev: clean comments flagged /10k", -1),
    ("real", "conda", "toxic_tokens_caught_pct", "CONDA (Dota 2): toxic tokens caught, %", +1),
    ("real", "conda", "other_tokens_censored_per_10k", "CONDA (Dota 2): other tokens censored /10k", -1),
] + [
    ("real", dataset, f"{label}_flagged_pct", f"{title}: {label} posts flagged, %", 0 if label == "normal" else +1)
    for dataset, title, labels in (
        ("hatexplain_twitter", "HateXplain Twitter", ("hate", "offensive", "normal")),
        ("hatexplain_gab", "HateXplain Gab", ("hate", "offensive", "normal")),
        ("davidson", "Davidson (Twitter)", ("hate", "offensive", "normal")),
        ("olid", "OLID (Twitter)", ("offensive", "normal")),
    )
    for label in labels
] + [
    ("robustness", "noisyhate", "still_caught_when_disguised_pct", "NoisyHate: still caught when disguised, %", +1),
    ("robustness", "homoglyph_tweets", "still_caught_when_disguised_pct", "Homoglyph tweets: still caught, %", +1),
    ("robustness", "homoglyph_tweets", "flagged_only_when_disguised_per_10k", "Homoglyph tweets: flagged only disguised /10k", -1),
    ("robustness", "homoglyph_terms", "still_caught_when_disguised_pct", "Real-world homoglyph terms: still caught, %", +1),
    ("robustness", "synthetic", "variants_caught_pct", "Synthetic variants caught (phonetic aside), %", +1),
    ("hate", "jigsaw", "threat_without_profanity_caught_pct", "Jigsaw: threats without profanity caught, %", +1),
    ("hate", "jigsaw", "identity_hate_without_profanity_caught_pct", "Jigsaw: identity hate without profanity caught, %", +1),
    ("hate", "jigsaw", "insult_without_profanity_caught_pct", "Jigsaw: insults without profanity caught, %", +1),
    ("hate", "hatecheck", "hateful_caught_pct", "HateCheck: hateful caught, %", +1),
    ("hate", "hatecheck", "non_hateful_flagged_pct", "HateCheck: non-hateful flagged (profanity aside), %", -1),
    ("hate", "mhs", "hate_caught_pct", "Measuring Hate Speech: hate caught, %", +1),
    ("hate", "mhs", "violent_hate_caught_pct", "Measuring Hate Speech: calls for violence caught, %", +1),
    ("hate", "mhs", "counter_speech_flagged_pct", "Measuring Hate Speech: counter speech flagged, %", -1),
] + [("clean", corpus, "lines_flagged_per_10k", f"Clean {corpus}: lines flagged /10k", -1) for corpus in CLEAN_CORPORA] \
  + [("clean", corpus, "flagged_beyond_default_per_10k", f"Clean {corpus}: flagged beyond default /10k", -1) for corpus in CLEAN_CORPORA]


def lookup(results, mode, section, dataset, metric):
    return (results or {}).get("modes", {}).get(mode, {}).get(section, {}).get(dataset, {}).get(metric)


def print_report(results, baseline, flags, old_flags):
    for mode, result in results["modes"].items():
        print(f"\n## {mode}  ({result['seconds']} s)\n")
        rulers = {name: lookup(results, mode, "real", name, "lexical_words_caught_pct") for name in ("twitch", "youtube", "reddit")}
        rulers = {name: value for name, value in rulers.items() if value is not None}
        if rulers:
            worst = min(rulers, key=rulers.get)
            print(f"Target, the worst held-out ruler: {worst} {rulers[worst]}% of the words a list can catch\n")
        print("| Metric | Now | Baseline | Items +better / −worse |")
        print("|---|---|---|---|")
        for section, dataset, metric, title, better in HEADLINE:
            now = lookup(results, mode, section, dataset, metric)
            if now is None:
                continue
            old = lookup(baseline, mode, section, dataset, metric)
            # The same items before and after: a change counts only when the flips are unlikely to be chance
            new_flags, before = flags.get((mode, section, dataset, metric)), old_flags.get((mode, section, dataset, metric))
            paired, significant = "", True
            if new_flags is not None and before is not None and len(new_flags) == len(before):
                gained = sum(1 for a, b in zip(before, new_flags) if b and not a)
                lost = sum(1 for a, b in zip(before, new_flags) if a and not b)
                fixed, broken = (lost, gained) if better < 0 else (gained, lost)
                paired = f"+{fixed} / −{broken}"
                significant = sign_p(fixed, broken) < 0.05
            mark = ""
            if better and old is not None and now != old and significant:
                mark = " ✅" if (now - old) * better > 0 else " ⚠️"
            print(f"| {title} | {now}{mark} | {'—' if old is None else old} | {paired} |")
        jigsaw = result.get("real", {}).get("jigsaw")
        if jigsaw:
            print("\nJigsaw misses by cause: " + ", ".join(f"{c} {p}%" for c, p in jigsaw["miss_causes_pct"].items()))
        synthetic = result.get("robustness", {}).get("synthetic")
        if synthetic:
            print("Synthetic by family: " + ", ".join(f"{f} {p}%" for f, p in synthetic["by_family_pct"].items()))


def slim(value):
    """Numbers only, for the committed baseline."""
    if isinstance(value, dict):
        kept = {k: slim(v) for k, v in value.items()}
        return {k: v for k, v in kept.items() if v is not None}
    if isinstance(value, (int, float)):
        return value
    return None


def git_commit():
    try:
        out = subprocess.run(["git", "-C", str(REPO), "describe", "--always", "--dirty"], capture_output=True, text=True)
        return out.stdout.strip() or None
    except OSError:
        return None


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--modes", nargs="+", choices=list(MODES), default=list(MODES))
    parser.add_argument("--only", nargs="+", choices=LAYERS, default=list(LAYERS))
    parser.add_argument("--save-baseline", action="store_true")
    args = parser.parse_args()
    if not (DATA / "jigsaw" / "train.csv").exists():
        print("No data: run python evals/fetch.py first", file=sys.stderr)
        return 1
    if "default" not in args.modes:
        args.modes.insert(0, "default")  # the other modes are compared with it
    # An old install loads old lists, and the numbers then say nothing about src/data
    loaded = pathlib.Path(zaraza.__file__).parent / "faster_profanity_data" / "en"
    stale = [
        path.name for path in loaded.glob("*.txt")
        if path.read_bytes().replace(b"\r\n", b"\n") != (WORDS / "profanity_words" / path.name).read_bytes().replace(b"\r\n", b"\n")
    ]
    if stale:
        print("warning: the installed zaraza loads word lists that differ from src/data, reinstall it: " + ", ".join(stale), file=sys.stderr)

    print("loading data…", flush=True)
    data = {}
    if "real" in args.only or "hate" in args.only:
        data["jigsaw"] = load_jigsaw()
    if "real" in args.only:
        data["toxic_spans"], data["conda"], data["social"], data["civil"] = load_toxic_spans(), load_conda(), load_social(), load_civil()
        data["twitch"], data["twitch_dev"] = load_twitch(), load_twitch("twitch_dev")
        data["youtube"], data["youtube_dev"] = load_youtube(), load_youtube("youtube_dev")
        data["reddit"], data["reddit_dev"] = load_reddit(), load_reddit("reddit_dev")
        reasons = MissReasons()
    if "hate" in args.only:
        data["hatecheck"], data["mhs"] = load_hatecheck(), load_mhs()
    if "robustness" in args.only:
        data["noisyhate"], data["homoglyph_tweets"], data["homoglyph_terms"] = load_noisyhate(), load_homoglyph_tweets(), load_homoglyph_terms()
        data["synthetic"] = load_synthetic()
        if data["synthetic"][0] is None:
            print("No synthetic set: run python evals/synthetic/build.py to include it", file=sys.stderr)
    if "clean" in args.only:
        data["clean"] = {c: (DATA / "clean" / f"{c}.txt").read_text(encoding="utf-8").split("\n")[:-1] for c in CLEAN_CORPORA}

    results = {
        "date": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "commit": git_commit(),
        "zaraza": getattr(zaraza, "__file__", None),
        "modes": {},
    }
    default_flags = {}
    for mode in args.modes:
        print(f"running {mode}…", flush=True)
        detector = Detector(mode)
        start = time.perf_counter()
        result = {}
        base = None if mode == "default" else default_flags
        if "real" in args.only:
            result["real"] = {
                "jigsaw": eval_jigsaw(detector, data["jigsaw"], reasons),
                "toxic_spans": eval_toxic_spans(detector, data["toxic_spans"]),
                "conda": eval_conda(detector, data["conda"]),
                "civil": eval_civil(detector, data["civil"]),
            } | eval_social(detector, data["social"])
            for name in ("twitch", "twitch_dev", "youtube", "youtube_dev", "reddit", "reddit_dev"):
                if data[name]:
                    result["real"][name] = eval_twitch(detector, data[name])
        if "robustness" in args.only:
            result["robustness"] = {name: eval_pairs(detector, data[name]) for name in ("noisyhate", "homoglyph_tweets", "homoglyph_terms")}
            recall, precision = data["synthetic"]
            if recall is not None:
                result["robustness"]["synthetic"], flags = eval_synthetic(detector, recall, precision, base and base.get("synthetic"))
                if mode == "default":
                    default_flags["synthetic"] = flags
        if "hate" in args.only:
            result["hate"] = {
                "jigsaw": eval_jigsaw_hate(detector, data["jigsaw"]),
                "hatecheck": eval_hatecheck(detector, data["hatecheck"]),
                "mhs": eval_mhs(detector, data["mhs"]),
            }
        if "clean" in args.only:
            result["clean"] = {}
            for corpus, lines in data["clean"].items():
                result["clean"][corpus], flags = eval_clean(detector, lines, base and base.get(corpus))
                if mode == "default":
                    default_flags[corpus] = flags
        result["seconds"] = round(time.perf_counter() - start, 1)
        results["modes"][mode] = result

    # Per-item flags (the name@ entries) go to results/, not into the json
    flags = {}
    for mode, result in results["modes"].items():
        for section, datasets in result.items():
            for dataset, metrics in datasets.items() if isinstance(datasets, dict) else ():
                for key in [key for key in metrics if key.endswith("@")]:
                    flags[(mode, section, dataset, key[:-1])] = metrics.pop(key)
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    baseline_path = ROOT / "baseline.json"
    baseline = json.loads(baseline_path.read_text(encoding="utf-8")) if baseline_path.exists() else None
    old_flags = pickle.loads((out / "baseline_flags.pkl").read_bytes()) if (out / "baseline_flags.pkl").exists() else {}
    print_report(results, baseline, flags, old_flags)

    (out / "latest.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nFull results: {(out / 'latest.json').relative_to(REPO)}")
    if args.save_baseline:
        saved = {"date": results["date"], "commit": results["commit"], "modes": slim(results["modes"])}
        baseline_path.write_text(json.dumps(saved, indent=1) + "\n", encoding="utf-8")
        (out / "baseline_flags.pkl").write_bytes(pickle.dumps(flags))
        print(f"Saved {baseline_path.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
