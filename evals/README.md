# Evals

Synthetic benchmarks say what we catch from generated variants. These evals add the
questions that decide whether zaraza is useful in practice: how much real profanity
gets through, how robust that is to people disguising words, and how often clean text
gets censored.

```
pip install . pyarrow           # zaraza from this checkout, pyarrow for parquet corpora
python evals/fetch.py           # ~700 MB of datasets into evals/data (git-ignored)
python evals/synthetic/build.py # synthetic obfuscation set
python evals/run.py             # all metrics per mode, compared to baseline.json
python evals/run.py --save-baseline
```

`--modes` and `--only real robustness clean` narrow a run. Every mode is measured:
`default`, `deobfuscate`, `ambiguous`, `both`.

## Real labelled text

| Dataset | What it is | Metrics |
|---|---|---|
| Jigsaw | Wikipedia talk pages, 2017, 224k comments | obscene comments caught; unlabelled comments flagged; misses by rough cause |
| Toxic Spans | Civil Comments with character spans, SemEval 2021 | Profane/Obscene spans (marked by most annotators) caught; censored characters outside any annotated span |
| CONDA | Dota 2 chat, 45k utterances, token labels (ACL 2021) | toxic tokens caught; other tokens censored; top missed toxic tokens |

Jigsaw's "unlabelled" comments are not clean: raters left `wtf` or `fucking` unlabelled
when the comment was not obscene as a whole, so that number is an upper bound for false
positives, not the false positive rate. CONDA's toxic tokens include insults without
profanity (`noob`, `retard`), so its catch rate also shows the gap between profanity and
toxicity. It is the closest set to production: players there knew about chat filters.

## Robustness: the same text plain and disguised

| Dataset | What it is |
|---|---|
| NoisyHate | Civil Comments rewritten by people to dodge filters, with the original |
| Homoglyph tweets | tweets with letters swapped for look-alikes, with the original |
| Homoglyph terms | real-world homoglyph spellings collected from Twitter |
| Synthetic | generated variants of dictionary words: leet, masks, phonetic spellings, invisible characters, separators, Unicode look-alikes; plus benign texts that must stay unflagged |

For the pairs the labels do not matter: of the plain texts zaraza flags, what share of
the disguised versions it still flags.

The synthetic generators in `synthetic/` were recovered from the fuzzing round of
2026-10-30. The dictionary has changed since, so the numbers differ from that round's.

## Clean text

200 000 lines each of Gutenberg (65 books), Wikitext-103, C4, CC-News and Gazeta (Russian
news): lines flagged per 10 000, lines flagged beyond the default mode (the cost of a
flag) and the words behind them. Not every flagged line is wrong: Joyce and Twain use real
profanity and slurs, news quotes people. Read `flagged_top_words` in
`results/latest.json` before calling something a false positive.
