from fractions import Fraction


def counts(report):
    spans = report["spans"]
    messages = report["counts"]
    return {
        "tp": spans["tp"], "fp": spans["fp"], "fn": spans["fn"],
        "clean": messages["clean"], "clean_flagged": messages["clean_flagged"],
        "overmasked": messages["positive_overmasked"], "messages": messages["messages"],
    }


def snapshot(report):
    return {"total": counts(report), **{tag: counts(group) for tag, group in report["by_tag"].items()}}


def rates(values):
    tp, fp, fn = (values[key] for key in ("tp", "fp", "fn"))
    result = {}
    if tp + fn:
        result["precision"] = Fraction(tp, tp + fp or 1)
        result["recall"] = Fraction(tp, tp + fn)
        result["f1"] = Fraction(2 * tp, 2 * tp + fp + fn)
    return result


def regressions(previous, current):
    if not previous or "quality" not in previous:
        return ["missing_baseline"]
    if previous["fingerprint"] != current["fingerprint"]:
        return ["dataset_changed"]
    before, after = previous["quality"], current["quality"]
    if before.keys() != after.keys():
        return ["categories_changed"]
    failures = []
    for group, old in before.items():
        new = after[group]
        if (old["messages"], old["clean"], old["tp"] + old["fn"]) != (
            new["messages"], new["clean"], new["tp"] + new["fn"]
        ):
            failures.append(f"{group}.support")
            continue
        now = rates(new)
        for key, value in rates(old).items():
            if now[key] < value:
                failures.append(f"{group}.{key}")
        if not new["tp"] and new["fp"] > old["fp"]:
            failures.append(f"{group}.fp")
        for key in ("clean_flagged", "overmasked"):
            if new[key] > old[key]:
                failures.append(f"{group}.{key}")
    return failures
