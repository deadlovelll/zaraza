import csv
import json
import warnings
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
CLEAN_CORPORA = ("gutenberg", "wikitext", "c4", "cc_news", "gazeta_ru")
JIGSAW_LABELS = ("toxic", "severe_toxic", "obscene", "threat", "insult", "identity_hate")

csv.field_size_limit(1 << 30)


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)


def read_jsonl(path):
    with path.open(encoding="utf-8") as stream:
        for i, line in enumerate(stream, 1):
            try:
                item = json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError(f"{path}:{i}: {error.msg}") from error
            if not isinstance(item, dict):
                raise ValueError(f"{path}:{i}: object")
            yield item


def parquet(path):
    path.stat()
    from pyarrow.parquet import ParquetFile

    return ParquetFile(path)


def indexed(path):
    rows = {}
    for i, item in enumerate(read_jsonl(path), 1):
        row = item.get("row")
        if type(row) is not int or row < 0 or row in rows:
            raise ValueError(f"{path}:{i}: row={row!r}")
        rows[row] = item
    if not rows:
        raise ValueError(f"{path}: empty")
    return rows


def valid_fragment(value):
    if isinstance(value, str):
        return bool(value.strip())
    return isinstance(value, list) and len(value) == 2 and all(type(i) is int for i in value)


def twitch_texts(path, labels):
    rows = iter(sorted(labels))
    row = next(rows)
    texts = {}
    offset = 0
    with parquet(path) as file:
        for batch in file.iter_batches(columns=[file.schema_arrow.names[0]]):
            messages = batch.column(0)
            while row < offset + len(messages):
                texts[row] = messages[row - offset].as_py()
                row = next(rows, None)
                if row is None:
                    return texts
            offset += len(messages)
    return texts


def load_labelled(name):
    source = name.removesuffix("_dev")
    if source not in ("twitch", "youtube", "reddit"):
        raise ValueError(name)
    labels = indexed(ROOT / "labels" / f"{name}.jsonl")
    other = source if name.endswith("_dev") else f"{source}_dev"
    peer = ROOT / "labels" / f"{other}.jsonl"
    if peer.is_file():
        overlap = labels.keys() & indexed(peer).keys()
        if overlap:
            raise ValueError(f"{name}/{other}: duplicate row={min(overlap)}")
    for row, item in labels.items():
        hide, tags = item.get("hide"), item.get("tags")
        if not isinstance(hide, list) or not all(map(valid_fragment, hide)):
            raise ValueError(f"{name}[{row}].hide")
        if not isinstance(tags, list) or not all(isinstance(t, str) and t.strip() for t in tags):
            raise ValueError(f"{name}[{row}].tags")

    folder = DATA / source
    if source == "youtube":
        texts = {i: r.get("CommentText") for i, r in enumerate(read_csv(folder / "comments.csv")) if i in labels}
    elif source == "reddit":
        texts = {i: r.get("text") for i, r in indexed(folder / "comments.jsonl").items()}
    else:
        texts = twitch_texts(folder / "train.parquet", labels)

    result = []
    for row, item in labels.items():
        if row not in texts:
            raise ValueError(f"{name}[{row}]: missing")
        text = texts[row]
        if source == "twitch" and text is None:
            text = ""
        if not isinstance(text, str):
            raise ValueError(f"{name}[{row}].text")
        if source == "twitch":
            text = " ".join(text.split())
        result.append((text, item["hide"], item["tags"]))
    return result


def load_clean(name):
    with (DATA / "clean" / f"{name}.txt").open(encoding="utf-8") as stream:
        return [line.rstrip("\n") for line in stream]


def load_jigsaw():
    def labels(row):
        return {key: int(row[key]) for key in JIGSAW_LABELS}

    folder = DATA / "jigsaw"
    rows = [(r["comment_text"], labels(r)) for r in read_csv(folder / "train.csv")]
    test = {r["id"]: labels(r) for r in read_csv(folder / "test_labels.csv") if r["toxic"] != "-1"}
    rows.extend((r["comment_text"], test[r["id"]]) for r in read_csv(folder / "test.csv") if r["id"] in test)
    return rows


def load_toxic_spans():
    folder = DATA / "toxic_spans"
    comments = {r["comment_id"]: r["comment_text"] for r in read_csv(folder / "comments.csv")}
    annotations = {r["annotation"]: r["comment_id"] for r in read_csv(folder / "annotations.csv")}
    totals = Counter(annotations.values())
    toxic = defaultdict(set)
    profane = defaultdict(set)
    for row in read_csv(folder / "spans.csv"):
        key = row["annotation"]
        comment = annotations.get(key)
        if comment not in comments:
            continue
        chars = range(max(0, int(row["start"])), min(len(comments[comment]), int(row["end"])))
        toxic[comment].update(chars)
        if row["type"] == "Profane/Obscene":
            profane[key].update(chars)
    votes = defaultdict(Counter)
    for key, chars in profane.items():
        votes[annotations[key]].update(chars)
    return [
        (text, {i for i, count in votes[key].items() if count * 2 > totals[key]}, toxic[key])
        for key, text in comments.items()
    ]


def load_conda():
    rows = []
    for split in ("train", "valid"):
        rejected = 0
        for row in read_csv(DATA / "conda" / f"{split}.csv"):
            tokens, slots = row["tokenized"].split(), row["slotClasses"].split()
            if tokens and len(tokens) == len(slots):
                rows.append((tokens, slots))
            else:
                rejected += 1
        if rejected:
            warnings.warn(f"conda/{split}: skipped={rejected}")
    return rows


def load_hatexplain():
    data = json.loads((DATA / "hatexplain" / "dataset.json").read_text(encoding="utf-8"))
    rows = []
    for key, item in data.items():
        labels = Counter(r["label"] for r in item["annotators"])
        label, count = labels.most_common(1)[0]
        if count * 2 > len(item["annotators"]):
            source = "hatexplain_twitter" if key.endswith("twitter") else "hatexplain_gab"
            rows.append((source, "hate" if label == "hatespeech" else label, " ".join(item["post_tokens"])))
    return rows


def load_davidson():
    labels = ("hate", "offensive", "normal")
    return [
        ("davidson", labels[int(row["class"])], row["tweet"])
        for row in read_csv(DATA / "davidson" / "labeled_data.csv")
    ]


def load_olid():
    rows = []
    for split in ("train", "validation", "test"):
        with parquet(DATA / "olid" / f"{split}.parquet") as file:
            for row in file.read(columns=["text", "label"]).to_pylist():
                rows.append(("olid", "offensive" if row["label"] == 1 else "normal", row["text"]))
    return rows


def load_civil():
    with parquet(DATA / "civil" / "test.parquet") as file:
        return file.read(columns=["text", "toxicity", "obscene", "insult", "threat", "identity_attack"]).to_pylist()


def load_noisyhate():
    return [
        (r["clean_version"], r["perturbed_version"])
        for r in read_csv(DATA / "noisyhate" / "pairs.csv")
        if r["clean_version"] and r["perturbed_version"]
    ]


def load_homoglyph_tweets():
    return [
        (r["original_tweet"], r["altered_tweet"])
        for r in read_csv(DATA / "homoglyph" / "tweets.csv")
        if r["altered"] == "1"
    ]


def load_homoglyph_terms():
    terms = json.loads((DATA / "homoglyph" / "real_world_terms.json").read_text(encoding="utf-8"))
    return [(f"you are a {word} ok", f"you are a {v} ok") for word, variants in terms.items() for v in variants]


def load_synthetic():
    folder = DATA / "synthetic"
    return list(read_jsonl(folder / "recall.jsonl")), list(read_jsonl(folder / "precision.jsonl"))


def load_hatecheck():
    return list(read_csv(DATA / "hatecheck" / "test.csv"))


def load_mhs():
    groups = {}
    columns = ["comment_id", "text", "hate_speech_score", "violence"]
    with parquet(DATA / "mhs" / "measuring-hate-speech.parquet") as file:
        for row in file.read(columns=columns).to_pylist():
            group = groups.setdefault(row["comment_id"], [row["text"], row["hate_speech_score"], 0, 0])
            group[2] += row["violence"] or 0
            group[3] += 1
    return [(text, score, total / n) for text, score, total, n in groups.values()]
