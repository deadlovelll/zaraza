import csv
import gzip
import hashlib
import json
import warnings
from collections import Counter
from functools import lru_cache
from pathlib import Path
from unicodedata import normalize

if __package__:
    from .contrast import load_contrast
    from .neutral import load_neutral
else:
    from contrast import load_contrast
    from neutral import load_neutral

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
LABELLED = ("twitch", "youtube", "reddit")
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


def valid_fragment(value, tags, length):
    if isinstance(value, dict):
        start, end, labels = (value.get(k) for k in ("start", "end", "tags"))
        return (type(start) is int and type(end) is int and 0 <= start < end <= length
                and isinstance(labels, list) and bool(labels) and all(t in tags for t in labels))
    if len(tags) > 1:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    return isinstance(value, list) and len(value) == 2 and all(type(i) is int for i in value)


def corpus(name):
    folder = ROOT / "corpora"
    entry = json.loads((folder / "manifest.json").read_text(encoding="utf-8")).get(name)
    if not entry:
        raise ValueError(f"{name}: missing manifest entry")
    path = folder / f"{name}.jsonl.gz"
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != entry["sha256"]:
        raise ValueError(f"{path}: SHA256")
    rows = [json.loads(line) for line in gzip.decompress(data).splitlines()]
    if not rows or len(rows) != entry["rows"]:
        raise ValueError(f"{path}: rows")
    return rows


def text_key(text):
    return " ".join(normalize("NFKC", text).casefold().split())


@lru_cache(maxsize=1)
def held_out_texts():
    keys = {text_key(text) for text, _, _ in load_contrast() + load_neutral()}
    for name in LABELLED:
        keys.update(text_key(row[0]) for row in load_labelled(name))
    return frozenset(keys)


def load_labelled(name, raw=False):
    source = name.removesuffix("_dev")
    if source not in LABELLED:
        raise ValueError(name)
    labels = indexed(ROOT / "labels" / f"{name}.jsonl")
    other = source if name.endswith("_dev") else f"{source}_dev"
    peer = indexed(ROOT / "labels" / f"{other}.jsonl")
    overlap = labels.keys() & peer.keys()
    if overlap:
        raise ValueError(f"{name}/{other}: duplicate row={min(overlap)}")
    rows = corpus(source)
    texts = {item["row"]: item["text"] for item in rows}
    if len(rows) != len(texts) or texts.keys() != (labels.keys() | peer.keys()):
        raise ValueError(f"{source}: row mismatch")

    exclude = held_out_texts() if not raw and name.endswith("_dev") else ()
    result = []
    for row, item in labels.items():
        hide, tags, keep = item.get("hide"), item.get("tags"), item.get("keep", [])
        if not isinstance(tags, list) or not all(isinstance(t, str) and t.strip() for t in tags):
            raise ValueError(f"{name}[{row}].tags")
        text = texts[row]
        if not isinstance(text, str):
            raise ValueError(f"{name}[{row}].text")
        if not isinstance(hide, list) or not all(valid_fragment(v, tags, len(text)) for v in hide):
            raise ValueError(f"{name}[{row}].hide")
        if not isinstance(keep, list) or not all(
            isinstance(v, dict) and valid_fragment(v, tags, len(text)) for v in keep
        ):
            raise ValueError(f"{name}[{row}].keep")
        if not exclude or text_key(text) not in exclude:
            result.append((text, hide, tags, keep))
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
    return [(r["text"], set(r["profane"]), set(r["toxic"])) for r in corpus("toxic_spans")]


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
    rows = corpus("synthetic")
    return [r for r in rows if "variant" in r], [r for r in rows if "text" in r]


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
