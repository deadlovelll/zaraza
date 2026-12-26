from fractions import Fraction


def confusion(values):
    return {key: values[key] for key in ("tp", "fp", "fn")}


def counts(report):
    messages = report["counts"]
    return {
        **confusion(report["spans"]),
        "clean": messages["clean"], "clean_flagged": messages["clean_flagged"],
        "overmasked": messages["positive_overmasked"], "messages": messages["messages"],
    }


def snapshot(report):
    if "by_family" in report:
        families = report["by_family"]
        return {
            "messages": {**confusion(report["messages"]), "benign": report["counts"]["benign"]},
            **{
                f"family.{name}": {"detected": families["flagged"][name], "variants": total}
                for name, total in families["counts"].items()
            },
        }
    if "profane_spans" in report:
        return {
            "profane_spans": confusion(report["profane_spans"]),
            "profane_characters": {
                **confusion(report["profane_characters"]), "outside": report["counts"]["outside"],
            },
        }
    return {"total": counts(report), **{tag: counts(group) for tag, group in report["by_tag"].items()}}


def rates(values):
    tp, fp, fn = (values[key] for key in ("tp", "fp", "fn"))
    result = {}
    if tp + fn:
        result["precision"] = Fraction(tp, tp + fp or 1)
        result["recall"] = Fraction(tp, tp + fn)
        result["f1"] = Fraction(2 * tp, 2 * tp + fp + fn)
    return result


def support(values):
    return values["tp"] + values["fn"], values.get("messages"), values.get("clean"), values.get("benign")


def outside_rate(values):
    return Fraction(values["outside"], values["tp"] + values["fp"] or 1)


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
        if "variants" in old:
            if new["variants"] != old["variants"]:
                failures.append(f"{group}.support")
            elif new["detected"] < old["detected"]:
                failures.append(f"{group}.recall")
            continue
        if support(old) != support(new):
            failures.append(f"{group}.support")
            continue
        now = rates(new)
        for key, value in rates(old).items():
            if now[key] < value:
                failures.append(f"{group}.{key}")
        if ("benign" in new or not new["tp"]) and new["fp"] > old["fp"]:
            failures.append(f"{group}.fp")
        if "outside" in old and outside_rate(new) > outside_rate(old):
            failures.append(f"{group}.censored_outside_annotations_pct")
        for key in ("clean_flagged", "overmasked"):
            if key in old and new[key] > old[key]:
                failures.append(f"{group}.{key}")
    return failures
