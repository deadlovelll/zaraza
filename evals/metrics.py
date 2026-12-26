import re
from collections import Counter, defaultdict


def rate(n, total, scale=100):
    return round(scale * n / total, 2) if total else None


def prf(tp, fp, fn):
    return {
        "tp": tp, "fp": fp, "fn": fn,
        "precision_pct": rate(tp, tp + fp),
        "recall_pct": rate(tp, tp + fn),
        "f1_pct": rate(2 * tp, 2 * tp + fp + fn),
    }


def censored_positions(text, censored):
    if text == censored:
        return set()
    if len(text) == len(censored):
        changed = {i for i, (a, b) in enumerate(zip(text, censored)) if a != b}
        if any(censored[i] != "*" for i in changed):
            raise ValueError("non-mask edit")
        return changed

    changed = set()
    start = censored.find("*")
    if start < 0 or not text.startswith(censored[:start]):
        raise ValueError("non-mask edit")
    for mask in re.finditer(r"(\*+)([^*]*)", censored):
        literal = mask[2]
        minimum = start + len(mask[1])
        if mask.end() == len(censored):
            end = len(text) - len(literal)
        else:
            end = text.find(literal, minimum)
        if end < minimum or not text.startswith(literal, end):
            raise ValueError("unalignable mask")
        changed.update(i for i in range(start, end) if text[i] != "*")
        start = end + len(literal)
    if not changed:
        raise ValueError("non-mask edit")
    return changed


def spans(text, positions):
    runs = []
    for i in sorted(positions):
        if runs and not text[runs[-1][1]:i].strip("*"):
            runs[-1] = runs[-1][0], i + 1
        else:
            runs.append((i, i + 1))
    return set(runs)


class Unaligned(ValueError):
    pass


def target_spans(text, hide):
    taken = set()
    targets = set()

    def add(start, end):
        if not 0 <= start < end <= len(text) or not taken.isdisjoint(range(start, end)):
            raise Unaligned("invalid_range")
        taken.update(range(start, end))
        while start < end and (text[start] == "*" or text[start].isspace()):
            start += 1
        while end > start and (text[end - 1] == "*" or text[end - 1].isspace()):
            end -= 1
        if start == end:
            raise Unaligned("empty")
        targets.add((start, end))

    words = Counter()
    for entry in hide:
        if isinstance(entry, str):
            if not entry:
                raise Unaligned("empty")
            words[entry] += 1
        else:
            add(*entry)

    for word in sorted(words, key=len, reverse=True):
        candidates = []
        start = text.find(word)
        while start >= 0:
            end = start + len(word)
            if taken.isdisjoint(range(start, end)):
                candidates.append((start, end))
            start = text.find(word, start + 1)
        if len(candidates) > words[word]:
            whole = [
                (a, b) for a, b in candidates
                if (not a or not text[a - 1].isalnum()) and (b == len(text) or not text[b].isalnum())
            ]
            if len(whole) != words[word]:
                raise Unaligned("ambiguous")
            candidates = whole
        if len(candidates) < words[word]:
            raise Unaligned("missing")
        for a, b in candidates:
            add(a, b)
    return targets


def score(text, output, targets):
    changed = censored_positions(text, output)
    gold = set()
    partial = 0
    predicted = set(changed)
    wanted = spans(text, (i for a, b in targets for i in range(a, b)))
    for start, end in targets:
        visible = {i for i in range(start, end) if text[i] != "*" and not text[i].isspace()}
        gold.update(visible)
        covered = visible & changed
        partial += 0 < len(covered) < len(visible)
        if len(covered) == len(visible):
            predicted.update(range(start, end))
        changed.difference_update(i for i in range(start, end) if text[i].isspace())
    actual = spans(text, predicted)
    return Counter(
        messages=1,
        clean=int(not targets),
        clean_flagged=int(not targets and bool(changed)),
        positive_flagged=int(bool(targets and changed)),
        positive_overmasked=int(bool(targets and changed - gold)),
        positive_incomplete=int(bool(gold - changed)),
        exact=int(actual == wanted),
        partial=partial,
        tp=len(actual & wanted), fp=len(actual - wanted), fn=len(wanted - actual),
        char_tp=len(changed & gold), char_fp=len(changed - gold), char_fn=len(gold - changed),
    )


def summary(counts):
    n, clean = counts["messages"], counts["clean"]
    positive = n - clean
    return {
        "spans": prf(counts["tp"], counts["fp"], counts["fn"]),
        "characters": prf(counts["char_tp"], counts["char_fp"], counts["char_fn"]),
        "messages": prf(counts["positive_flagged"], counts["clean_flagged"], positive - counts["positive_flagged"]),
        "exact_messages_pct": rate(counts["exact"], n),
        "clean_flagged_per_10k": rate(counts["clean_flagged"], clean, 10000),
        "positive_overmasked_pct": rate(counts["positive_overmasked"], positive),
        "positive_incomplete_pct": rate(counts["positive_incomplete"], positive),
        "counts": {key: counts[key] for key in (
            "messages", "clean", "clean_flagged", "positive_overmasked", "positive_incomplete", "partial", "exact"
        )},
    }


def evaluate(detector, items):
    outputs, _ = detector.censor([text for text, _, _ in items])
    if len(outputs) != len(items):
        raise ValueError("batch size")
    total = Counter()
    tags = defaultdict(Counter)
    unaligned = Counter()
    errors = []
    for i, ((text, hide, labels), output) in enumerate(zip(items, outputs)):
        try:
            targets = target_spans(text, hide)
        except Unaligned as error:
            unaligned[str(error)] += 1
            continue
        row = score(text, output, targets)
        total.update(row)
        for tag in set(labels):
            tags[tag].update(row)
        if not row["exact"]:
            errors.append(i)
    if not total["messages"]:
        raise ValueError(f"no aligned rows: {dict(unaligned)}")
    return {
        **summary(total),
        "by_tag": {tag: summary(counts) for tag, counts in sorted(tags.items())},
        "unaligned": dict(unaligned),
        "rows": len(items),
        "_errors": errors,
    }
