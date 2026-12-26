from collections import defaultdict
from functools import partial

if __package__:
    from . import sources
    from .metrics import censored_positions, prf, rate, spans
    from .synthetic.build import spellings
else:
    import sources
    from metrics import censored_positions, prf, rate, spans
    from synthetic.build import spellings


def grouped(groups):
    return {
        **{f"{name}_flagged_pct": rate(sum(flags), len(flags)) for name, flags in groups.items()},
        "counts": {name: len(flags) for name, flags in groups.items()},
    }


def checked_batch(detector, texts):
    outputs, flags = detector.censor(texts)
    if len(outputs) != len(texts) or len(flags) != len(texts):
        raise ValueError("batch size")
    return outputs, flags


def jigsaw(detector, rows):
    _, flags = detector.censor([text for text, _ in rows])
    obscene = [hit for (_, labels), hit in zip(rows, flags) if labels["obscene"]]
    unlabelled = [hit for (_, labels), hit in zip(rows, flags) if not any(labels.values())]
    return {
        "obscene_flagged_pct": rate(sum(obscene), len(obscene)),
        "unlabelled_flagged_per_10k": rate(sum(unlabelled), len(unlabelled), 10000),
        "counts": {"obscene": len(obscene), "unlabelled": len(unlabelled)},
    }


def civil(detector, rows):
    _, flags = detector.censor([r["text"] for r in rows])
    return grouped({
        label: [hit for row, hit in zip(rows, flags) if row[label] >= 0.5]
        for label in ("obscene", "insult", "threat", "identity_attack")
    } | {"non_toxic": [hit for row, hit in zip(rows, flags) if row["toxicity"] < 0.1]})


def social(detector, rows):
    _, flags = detector.censor([text for _, _, text in rows])
    groups = defaultdict(list)
    for (source, label, _), hit in zip(rows, flags):
        groups[f"{source}_{label}"].append(hit)
    return grouped(groups)


def toxic_spans(detector, rows):
    outputs, _ = checked_batch(detector, [text for text, _, _ in rows])
    correct = censored = expected = outside = 0
    exact = predicted_spans = expected_spans = 0
    for (text, gold, toxic), output in zip(rows, outputs):
        changed = censored_positions(text, output)
        target = {i for i in gold if text[i] != "*"}
        correct += len(changed & target)
        censored += len(changed)
        expected += len(target)
        outside += len(changed - toxic)
        actual = spans(text, changed)
        wanted = spans(text, target)
        exact += len(actual & wanted)
        predicted_spans += len(actual)
        expected_spans += len(wanted)
    return {
        "profane_characters": prf(correct, censored - correct, expected - correct),
        "profane_spans": prf(exact, predicted_spans - exact, expected_spans - exact),
        "censored_outside_annotations_pct": rate(outside, censored),
        "counts": {"outside": outside, "censored": censored},
    }


def conda(detector, rows):
    texts = [" ".join(tokens).replace("[SEPA]", "\n     ") for tokens, _ in rows]
    outputs, _ = detector.censor(texts)
    toxic = other = full = partial_hits = extra = 0
    for (tokens, labels), text, output in zip(rows, texts, outputs):
        changed = censored_positions(text, output)
        start = 0
        for token, label in zip(tokens, labels):
            end = start + len(token)
            target = {i for i in range(start, end) if text[i] != "*"}
            start = end + 1
            if token == "[SEPA]" or not target:
                continue
            masked = len(target & changed)
            if label == "T":
                toxic += 1
                full += masked == len(target)
                partial_hits += 0 < masked < len(target)
            else:
                other += 1
                extra += masked > 0
    return {
        "toxic_tokens_covered_pct": rate(full, toxic),
        "other_tokens_censored_per_10k": rate(extra, other, 10000),
        "counts": {"toxic": toxic, "fully_covered": full, "partial": partial_hits, "other": other, "extra": extra},
    }


def pairs(detector, rows):
    _, original = detector.censor([plain for plain, _ in rows])
    _, disguised = detector.censor([variant for _, variant in rows])
    retained = sum(a and b for a, b in zip(original, disguised))
    flagged = sum(original)
    added = sum(disguised) - retained
    return {
        "retained_pct": rate(retained, flagged),
        "newly_flagged_per_10k": rate(added, len(rows) - flagged, 10000),
        "counts": {"pairs": len(rows), "plain_flagged": flagged, "lost": flagged - retained, "added": added},
    }


def synthetic(detector, data):
    variants, benign = data
    _, detected = checked_batch(detector, [item["variant"] for item in variants])
    _, extras = checked_batch(detector, [item["text"] for item in benign])
    known = set(spellings("profanity")) | set(spellings("variant")) | set(spellings("ambiguous"))
    spellings_found = {"listed": [], "unlisted": []}
    families = defaultdict(list)
    for item, hit in zip(variants, detected):
        families[item["technique"].partition("/")[0]].append(hit)
        spellings_found["listed" if item["variant"].lower() in known else "unlisted"].append(hit)
    tp, fp = sum(detected), sum(extras)
    return {
        "messages": prf(tp, fp, len(variants) - tp),
        "by_spelling": grouped(spellings_found),
        "by_family": {**grouped(families), "flagged": {name: sum(hits) for name, hits in families.items()}},
        "benign_flagged_per_10k": rate(fp, len(benign), 10000),
        "counts": {"variants": len(variants), "benign": len(benign)},
    }


def jigsaw_hate(detector, rows):
    _, flags = detector.censor([text for text, _ in rows])
    groups = {}
    for key in ("threat", "identity_hate", "insult"):
        groups[key] = [hit for (_, labels), hit in zip(rows, flags) if labels[key]]
        groups[f"{key}_without_obscene_label"] = [
            hit for (_, labels), hit in zip(rows, flags) if labels[key] and not labels["obscene"]
        ]
    return grouped(groups)


def hatecheck(detector, rows):
    _, flags = detector.censor([r["test_case"] for r in rows])
    labels = defaultdict(list)
    functions = defaultdict(list)
    for row, hit in zip(rows, flags):
        labels[row["label_gold"]].append(hit)
        functions[row["functionality"]].append(hit)
    return grouped(labels) | {"by_functionality": grouped(functions)}


def mhs(detector, rows):
    _, flags = detector.censor([text for text, _, _ in rows])
    return grouped({
        "hate": [hit for (_, score, _), hit in zip(rows, flags) if score > 0.5],
        "violent_hate": [hit for (_, score, violence), hit in zip(rows, flags) if score > 0.5 and violence >= 3],
        "counter_speech": [hit for (_, score, _), hit in zip(rows, flags) if score < -1],
    })


def clean(detector, lines):
    _, flags = detector.censor(lines)
    return {
        "lines_flagged_per_10k": rate(sum(flags), len(lines), 10000),
        "counts": {"lines": len(lines), "flagged": sum(flags)},
    }


def jobs():
    return {
        "real": {
            "jigsaw": (sources.load_jigsaw, jigsaw),
            "civil": (sources.load_civil, civil),
            "toxic_spans": (sources.load_toxic_spans, toxic_spans),
            "conda": (sources.load_conda, conda),
            "hatexplain": (sources.load_hatexplain, social),
            "davidson": (sources.load_davidson, social),
            "olid": (sources.load_olid, social),
        },
        "robustness": {
            "noisyhate": (sources.load_noisyhate, pairs),
            "homoglyph_tweets": (sources.load_homoglyph_tweets, pairs),
            "homoglyph_terms": (sources.load_homoglyph_terms, pairs),
            "synthetic": (sources.load_synthetic, synthetic),
        },
        "hate": {
            "jigsaw": (sources.load_jigsaw, jigsaw_hate),
            "hatecheck": (sources.load_hatecheck, hatecheck),
            "mhs": (sources.load_mhs, mhs),
        },
        "clean": {name: (partial(sources.load_clean, name), clean) for name in sources.CLEAN_CORPORA},
    }
