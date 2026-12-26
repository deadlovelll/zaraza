import argparse
import gzip
import json
import pathlib
import re
import time
import urllib.request

DATA = pathlib.Path(__file__).resolve().parent / "data"
HF = "https://huggingface.co/datasets/"
JIGSAW = HF + "thesofakillers/jigsaw-toxic-comment-classification-challenge/resolve/main/"
TOXIC_SPANS = "https://raw.githubusercontent.com/ipavlopoulos/toxic_spans/master/data/"
HOMOGLYPH = "https://raw.githubusercontent.com/pcoopercoder/The-Lies-Characters-Tell/main/augment_with_homoglyphs/"
FREEBSD_DICT = "https://raw.githubusercontent.com/freebsd/freebsd-src/main/share/dict/"

FILES = {
    "jigsaw/train.csv": JIGSAW + "train.csv",
    "jigsaw/test.csv": JIGSAW + "test.csv",
    "jigsaw/test_labels.csv": JIGSAW + "test_labels.csv",
    "toxic_spans/comments.csv": TOXIC_SPANS + "comments.csv",
    "toxic_spans/annotations.csv": TOXIC_SPANS + "annotations.csv",
    "toxic_spans/spans.csv": TOXIC_SPANS + "spans.csv",
    "conda/train.csv": HF + "Matrix430/CONDA/resolve/main/train.csv",
    "conda/valid.csv": HF + "Matrix430/CONDA/resolve/main/valid.csv",
    "conda/test.csv": HF + "Matrix430/CONDA/resolve/main/test.csv",
    "noisyhate/pairs.csv": HF + "NoisyHate/Noisy_Hate_Data/resolve/main/toxic%20detection%20model%20test%20set%20with%20perturbations.csv",
    "homoglyph/tweets.csv": HOMOGLYPH + "augmented_data_drops.csv",
    "homoglyph/real_world_terms.json": HOMOGLYPH + "real_world_terms_with_homoglyphs.json",
    "hatecheck/test.csv": HF + "Paul/hatecheck/resolve/main/test.csv",
    "mhs/measuring-hate-speech.parquet": HF + "ucberkeley-dlab/measuring-hate-speech/resolve/main/measuring-hate-speech.parquet",
    "hatexplain/dataset.json": "https://raw.githubusercontent.com/hate-alert/HateXplain/master/Data/dataset.json",
    "davidson/labeled_data.csv": "https://raw.githubusercontent.com/t-davidson/hate-speech-and-offensive-language/master/data/labeled_data.csv",
    **{f"olid/{s}.parquet": HF + f"cardiffnlp/tweet_eval/resolve/main/offensive/{s}-00000-of-00001.parquet" for s in ("train", "validation", "test")},
    "twitch/train.parquet": HF + "lparkourer10/twitch_chat/resolve/main/data/train-00000-of-00001.parquet",
    "youtube/comments.csv": HF + "AmaanP314/youtube-comment-sentiment/resolve/main/youtube-comments-sentiment.csv",
    "civil/test.parquet": HF + "google/civil_comments/resolve/main/data/test-00000-of-00001.parquet",
    "dict/web2": FREEBSD_DICT + "web2",
    "dict/propernames": FREEBSD_DICT + "propernames",
    "dict/surnames.zip": "https://www2.census.gov/topics/genealogy/2010surnames/names.zip",
    "dict/places.zip": "https://download.geonames.org/export/dump/cities1000.zip",
    "raw/c4-validation-0.json.gz": HF + "allenai/c4/resolve/main/en/c4-validation.00000-of-00008.json.gz",
    "raw/wikitext-103-train-0.parquet": HF + "Salesforce/wikitext/resolve/main/wikitext-103-raw-v1/train-00000-of-00002.parquet",
    "raw/cc_news-0.parquet": HF + "vblagoje/cc_news/resolve/main/plain_text/train-00000-of-00005.parquet",
    "raw/gazeta-test.parquet": HF + "IlyaGusev/gazeta/resolve/main/default/test/0000.parquet",
}

GUTENBERG_BOOKS = [
    11, 16, 35, 36, 43, 46, 55, 74, 76, 84, 98, 100, 105, 113, 120, 121, 135, 141, 158, 161, 174, 205,
    219, 244, 345, 514, 600, 768, 829, 996, 1080, 1184, 1232, 1257, 1260, 1322, 1342, 1399, 1400, 1497,
    1524, 1661, 1727, 1952, 1998, 2097, 2148, 2542, 2554, 2591, 2600, 2701, 2814, 3207, 4217, 4300, 4363,
    5200, 5230, 6130, 8800, 16328, 25344, 28054, 64317,
]

LINES_PER_CORPUS = 200_000


def download(url, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".part")
    for attempt in range(3):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "zaraza-evals"})
            with urllib.request.urlopen(request, timeout=60) as response, open(partial, "wb") as out:
                while chunk := response.read(1 << 20):
                    out.write(chunk)
            partial.replace(target)
            return
        except OSError as error:
            if attempt == 2:
                raise
            print("retry", error, flush=True)
            time.sleep(5)


def write_lines(name, lines):
    target = DATA / "clean" / f"{name}.txt"
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(".part")
    count = 0
    with partial.open("w", encoding="utf-8") as stream:
        for line in lines:
            line = " ".join(line.split())
            if len(line) < 3:
                continue
            stream.write(line + "\n")
            count += 1
            if count == LINES_PER_CORPUS:
                break
    if not count:
        raise ValueError(name)
    partial.replace(target)
    print(target.name, count)


def parquet_column(path, column):
    import pyarrow.parquet

    with pyarrow.parquet.ParquetFile(path) as table:
        for batch in table.iter_batches(columns=[column], batch_size=4096):
            for text in batch.column(0).to_pylist():
                yield from (text or "").split("\n")


def gutenberg_lines():
    for book in GUTENBERG_BOOKS:
        target = DATA / "raw" / "gutenberg" / f"{book}.txt"
        if not target.exists():
            download(f"https://www.gutenberg.org/cache/epub/{book}/pg{book}.txt", target)
            time.sleep(1)
        text = target.read_text(encoding="utf-8", errors="replace")
        start = re.search(r"\*\*\* ?START OF.*?\*\*\*", text)
        end = re.search(r"\*\*\* ?END OF", text)
        text = text[start.end() if start else 0:end.start() if end else len(text)]
        for paragraph in re.split(r"\n\s*\n", text):
            yield paragraph


def c4_lines():
    with gzip.open(DATA / "raw" / "c4-validation-0.json.gz", "rt", encoding="utf-8") as f:
        for row in f:
            yield from json.loads(row)["text"].split("\n")


def wikitext_lines():
    for line in parquet_column(DATA / "raw" / "wikitext-103-train-0.parquet", "text"):
        if not line.strip().startswith("="):
            yield line


CORPORA = {
    "gutenberg": gutenberg_lines,
    "wikitext": wikitext_lines,
    "c4": c4_lines,
    "cc_news": lambda: parquet_column(DATA / "raw" / "cc_news-0.parquet", "text"),
    "gazeta_ru": lambda: (
        sentence
        for line in parquet_column(DATA / "raw" / "gazeta-test.parquet", "text")
        for sentence in re.split(r"(?<=[.!?…])\s+", line)
    ),
}


def reddit_comments():
    import pyarrow.parquet

    rows = set()
    for labels in (DATA.parent / "labels").glob("reddit*.jsonl"):
        with labels.open(encoding="utf-8") as stream:
            rows.update(row["row"] for row in map(json.loads, stream))
    if not rows:
        raise ValueError("reddit labels")
    kept, offset = [], 0
    for shard in range(26):
        path = DATA / "raw" / f"reddit-{shard:05d}.parquet"
        print(f"reddit {shard + 1}/26", flush=True)
        download(HF + f"cowWhySo/reddit_top_comments/resolve/main/data/train-{shard:05d}-of-00026.parquet", path)
        with pyarrow.parquet.ParquetFile(path) as table:
            for batch in table.iter_batches(columns=["top_comment", "subreddit"]):
                for i in range(batch.num_rows):
                    if offset + i in rows:
                        kept.append({"row": offset + i, "subreddit": batch.column(1)[i].as_py(),
                                     "text": batch.column(0)[i].as_py()})
                offset += batch.num_rows
        path.unlink()
        if len(kept) == len(rows):
            break
    if len(kept) != len(rows):
        raise ValueError(f"reddit {len(kept)}/{len(rows)}")
    target = DATA / "reddit" / "comments.jsonl"
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(".part")
    with partial.open("w", encoding="utf-8") as stream:
        for row in kept:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    partial.replace(target)
    print("reddit", len(kept))


def main():
    groups = {name.split("/")[0] for name in FILES} - {"raw"} | {"clean", "reddit"}
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", choices=sorted(groups), nargs="+")
    selected = parser.parse_args().only or groups
    for name, url in FILES.items():
        group = "clean" if name.startswith("raw/") else name.split("/")[0]
        target = DATA / name
        if group not in selected or target.exists():
            continue
        print(name, flush=True)
        download(url, target)
    if "clean" in selected:
        for name, lines in CORPORA.items():
            if not (DATA / "clean" / f"{name}.txt").exists():
                write_lines(name, lines())
    if "reddit" in selected and not (DATA / "reddit" / "comments.jsonl").exists():
        reddit_comments()


if __name__ == "__main__":
    main()
