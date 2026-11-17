"""Download the eval datasets into evals/data (git-ignored).

Usage: python evals/fetch.py

Needs pyarrow for the parquet corpora (pip install pyarrow). Files already present are
skipped, so the script can be rerun after a failed download.
"""

import gzip
import io
import json
import pathlib
import re
import sys
import time
import urllib.request

DATA = pathlib.Path(__file__).resolve().parent / "data"
HF = "https://huggingface.co/datasets/"
JIGSAW = HF + "thesofakillers/jigsaw-toxic-comment-classification-challenge/resolve/main/"
TOXIC_SPANS = "https://raw.githubusercontent.com/ipavlopoulos/toxic_spans/master/data/"
HOMOGLYPH = "https://raw.githubusercontent.com/pcoopercoder/The-Lies-Characters-Tell/main/augment_with_homoglyphs/"
FREEBSD_DICT = "https://raw.githubusercontent.com/freebsd/freebsd-src/main/share/dict/"

FILES = {
    # real comments with labels
    "jigsaw/train.csv": JIGSAW + "train.csv",
    "jigsaw/test.csv": JIGSAW + "test.csv",
    "jigsaw/test_labels.csv": JIGSAW + "test_labels.csv",
    "toxic_spans/comments.csv": TOXIC_SPANS + "comments.csv",
    "toxic_spans/annotations.csv": TOXIC_SPANS + "annotations.csv",
    "toxic_spans/spans.csv": TOXIC_SPANS + "spans.csv",
    # Dota 2 chat with token-level toxicity labels (CONDA, ACL 2021)
    "conda/train.csv": HF + "Matrix430/CONDA/resolve/main/train.csv",
    "conda/valid.csv": HF + "Matrix430/CONDA/resolve/main/valid.csv",
    "conda/test.csv": HF + "Matrix430/CONDA/resolve/main/test.csv",
    # the same text clean and disguised
    "noisyhate/pairs.csv": HF + "NoisyHate/Noisy_Hate_Data/resolve/main/toxic%20detection%20model%20test%20set%20with%20perturbations.csv",
    "homoglyph/tweets.csv": HOMOGLYPH + "augmented_data_drops.csv",
    "homoglyph/real_world_terms.json": HOMOGLYPH + "real_world_terms_with_homoglyphs.json",
    # hate and threats: functional tests (HateCheck, ACL 2021) and 39.6k scored comments (Measuring Hate Speech)
    "hatecheck/test.csv": HF + "Paul/hatecheck/resolve/main/test.csv",
    "mhs/measuring-hate-speech.parquet": HF + "ucberkeley-dlab/measuring-hate-speech/resolve/main/measuring-hate-speech.parquet",
    # Twitter and Gab: hate / offensive / normal (HateXplain, Davidson et al. 2017), offensive or not (OLID)
    "hatexplain/dataset.json": "https://raw.githubusercontent.com/hate-alert/HateXplain/master/Data/dataset.json",
    "davidson/labeled_data.csv": "https://raw.githubusercontent.com/t-davidson/hate-speech-and-offensive-language/master/data/labeled_data.csv",
    **{f"olid/{s}.parquet": HF + f"cardiffnlp/tweet_eval/resolve/main/offensive/{s}-00000-of-00001.parquet" for s in ("train", "validation", "test")},
    # held out: 8.9M Twitch chat messages (CC BY-SA 4.0); a fixed random sample is hand-labelled in evals/labels/twitch.jsonl
    "twitch/train.parquet": HF + "lparkourer10/twitch_chat/resolve/main/data/train-00000-of-00001.parquet",
    # held out: 1M YouTube comments, 2020-2025 (CC BY-SA 4.0); a fixed random sample is hand-labelled in evals/labels/youtube.jsonl
    "youtube/comments.csv": HF + "AmaanP314/youtube-comment-sentiment/resolve/main/youtube-comments-sentiment.csv",
    # held out: 97k comments rated by about 10 people each, never used to pick rules
    "civil/test.parquet": HF + "google/civil_comments/resolve/main/data/test-00000-of-00001.parquet",
    # word lists for the synthetic generators (the macOS /usr/share/dict files)
    "dict/web2": FREEBSD_DICT + "web2",
    "dict/propernames": FREEBSD_DICT + "propernames",
    # names that must stay visible, for evals/selfcheck.py: US surnames (public domain), places of 1000+ people (CC BY 4.0)
    "dict/surnames.zip": "https://www2.census.gov/topics/genealogy/2010surnames/names.zip",
    "dict/places.zip": "https://download.geonames.org/export/dump/cities1000.zip",
    # raw clean corpora, turned into clean/*.txt below
    "raw/c4-validation-0.json.gz": HF + "allenai/c4/resolve/main/en/c4-validation.00000-of-00008.json.gz",
    "raw/wikitext-103-train-0.parquet": HF + "Salesforce/wikitext/resolve/main/wikitext-103-raw-v1/train-00000-of-00002.parquet",
    "raw/cc_news-0.parquet": HF + "vblagoje/cc_news/resolve/main/plain_text/train-00000-of-00005.parquet",
    "raw/gazeta-test.parquet": HF + "IlyaGusev/gazeta/resolve/main/default/test/0000.parquet",
}

# Well-known books across periods and genres; Joyce and Twain are there on purpose,
# they contain real profanity and slurs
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
            print(f"     retry after {error}", flush=True)
            time.sleep(5)


def write_lines(name, lines):
    target = DATA / "clean" / f"{name}.txt"
    target.parent.mkdir(parents=True, exist_ok=True)
    kept = []
    for line in lines:
        line = " ".join(line.split())
        if len(line) >= 3:
            kept.append(line)
            if len(kept) == LINES_PER_CORPUS:
                break
    target.write_text("\n".join(kept) + "\n", encoding="utf-8")
    print(f"clean/{name}.txt: {len(kept)} lines")


def parquet_column(path, column):
    import pyarrow.parquet

    table = pyarrow.parquet.read_table(path, columns=[column])
    for text in table.column(column).to_pylist():
        yield from (text or "").split("\n")


def gutenberg_lines():
    for book in GUTENBERG_BOOKS:
        target = DATA / "raw" / "gutenberg" / f"{book}.txt"
        if not target.exists():
            download(f"https://www.gutenberg.org/cache/epub/{book}/pg{book}.txt", target)
            time.sleep(1)  # be polite to gutenberg.org
        text = target.read_text(encoding="utf-8", errors="replace")
        start = re.search(r"\*\*\* ?START OF.*?\*\*\*", text)
        end = re.search(r"\*\*\* ?END OF", text)
        text = text[start.end() if start else 0:end.start() if end else len(text)]
        # one line per paragraph, like the other corpora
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
    # an article is one line there, so split it into sentences like the other corpora's lines
    "gazeta_ru": lambda: (
        sentence
        for line in parquet_column(DATA / "raw" / "gazeta-test.parquet", "text")
        for sentence in re.split(r"(?<=[.!?…])\s+", line)
    ),
}


def reddit_comments():
    """The labelled Reddit comments (evals/labels/reddit*.jsonl) from the 26 shards of cowWhySo/reddit_top_comments
    (unlicense, 7.7 GB), one shard at a time, each deleted once read."""
    import pyarrow.parquet

    rows = set()
    for labels in (DATA.parent / "labels").glob("reddit*.jsonl"):
        rows |= {json.loads(line)["row"] for line in labels.read_text(encoding="utf-8").splitlines()}
    kept, offset = [], 0
    for shard in range(26):
        path = DATA / "raw" / f"reddit-{shard:05d}.parquet"
        print(f"get  reddit shard {shard + 1}/26", flush=True)
        download(HF + f"cowWhySo/reddit_top_comments/resolve/main/data/train-{shard:05d}-of-00026.parquet", path)
        table = pyarrow.parquet.read_table(path, columns=["top_comment", "subreddit"])
        for i, (text, subreddit) in enumerate(zip(table.column("top_comment").to_pylist(), table.column("subreddit").to_pylist())):
            if offset + i in rows:
                kept.append({"row": offset + i, "subreddit": subreddit, "text": text})
        offset += table.num_rows
        path.unlink()
    target = DATA / "reddit" / "comments.jsonl"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in kept), encoding="utf-8")
    print(f"reddit/comments.jsonl: {len(kept)} comments")


def main():
    for name, url in FILES.items():
        target = DATA / name
        if target.exists():
            continue
        print(f"get  {name}", flush=True)
        download(url, target)
    for name, lines in CORPORA.items():
        if not (DATA / "clean" / f"{name}.txt").exists():
            write_lines(name, lines())
    if not (DATA / "reddit" / "comments.jsonl").exists():
        reddit_comments()
    print("data ready in", DATA)
    return 0


if __name__ == "__main__":
    sys.exit(main())
