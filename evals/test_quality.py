import json
import unittest
from argparse import Namespace
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from unicodedata import normalize
from unittest.mock import Mock, patch

if __package__:
    from . import metrics, quality, run, sources
else:
    import metrics
    import quality
    import run
    import sources


class Frozen(unittest.TestCase):
    def test_locked(self):
        layers = run.jobs()
        run.check_frozen(layers)
        layers["cases"]["neutral"] = lambda: [], metrics.evaluate
        with self.assertRaisesRegex(ValueError, "neutral"):
            run.check_frozen(layers)

    def test_unique(self):
        seen = set()
        for load, _ in run.jobs()["cases"].values():
            for text, hide, tags in load():
                key = normalize("NFKC", text).casefold().strip(" .?!")
                self.assertTrue(key and tags and key not in seen)
                seen.add(key)
                self.assertEqual(len(metrics.target_spans(text, hide)), len(hide))

    def test_support(self):
        neutral = run.load_neutral()
        self.assertTrue(2000 <= len(neutral) <= 5000)
        self.assertFalse(any(hide for _, hide, _ in neutral))
        support = Counter((tag, bool(hide)) for _, hide, tags in run.load_contrast() for tag in tags)
        categories = ("profanity", "acronym", "disguised", "slur", "sexual", "hate", "threat")
        self.assertEqual(support, {(tag, hidden): 20 for tag in categories for hidden in (True, False)})

    def test_splits(self):
        protected = sources.held_out_texts()
        for name in run.LABELLED:
            labels = sources.ROOT / "labels"
            test = sources.indexed(labels / f"{name}.jsonl")
            dev = sources.indexed(labels / f"{name}_dev.jsonl")
            self.assertTrue(test.keys().isdisjoint(dev))
            raw = sources.load_labelled(name + "_dev", raw=True)
            selected = sources.load_labelled(name + "_dev")
            self.assertEqual(len(raw), len(dev))
            self.assertEqual(selected, [row for row in raw if sources.text_key(row[0]) not in protected])
            self.assertTrue(selected)

    def test_duplicates(self):
        self.assertEqual(sources.text_key("Ｔest   CASE "), sources.text_key("test case"))

    def test_bundled(self):
        sizes = {"twitch": 28000, "youtube": 16000, "reddit": 16000, "toxic_spans": 16100, "synthetic": 33954}
        with TemporaryDirectory() as folder, patch.object(sources, "DATA", Path(folder)):
            for name, count in sizes.items():
                with self.subTest(name=name):
                    rows = sources.corpus(name)
                    self.assertEqual(len(rows), count)
                    if name in sources.LABELLED:
                        self.assertTrue(all(set(r) == {"row", "text"} for r in rows))
                        rows = sources.load_labelled(name) + sources.load_labelled(name + "_dev", raw=True)
                        self.assertEqual(len(rows), count)
                        for item in rows:
                            targets, protected = metrics.annotations(*item)
                            self.assertEqual(len(targets), len(item[1]))
                            self.assertEqual(len(protected), len(item[3]))
            self.assertEqual(len(sources.load_toxic_spans()), sizes["toxic_spans"])
            self.assertEqual(list(map(len, sources.load_synthetic())), [33124, 830])

    def test_integrity(self):
        with TemporaryDirectory() as folder, patch.object(sources, "ROOT", Path(folder)):
            corpus = Path(folder, "corpora")
            corpus.mkdir()
            (corpus / "manifest.json").write_text('{"youtube":{"sha256":"wrong","rows":1}}')
            with self.assertRaises(FileNotFoundError):
                sources.corpus("youtube")
            (corpus / "youtube.jsonl.gz").write_bytes(b"corrupt")
            with self.assertRaisesRegex(ValueError, "SHA256"):
                sources.corpus("youtube")


class Quality(unittest.TestCase):
    def test_diagnostics_fail_check(self):
        args = Namespace(modes=["default"], only=["real", "robustness"], datasets=None,
                         strict=True, save_baseline=True, check=False)
        layers = {
            "real": {"toxic_spans": (lambda: [("a", {0}, {0})], run.diagnostics.toxic_spans)},
            "robustness": {"synthetic": (lambda: ([{"variant": "a", "technique": "leet"}],
                                                   [{"text": "b"}]), run.diagnostics.synthetic)},
        }
        with TemporaryDirectory() as folder, patch.object(run, "RESULTS", Path(folder)), \
                patch.object(run, "BASELINE", Path(folder, "baseline.json")), \
                patch.object(run, "Detector") as detector, patch("builtins.print"):
            detector.return_value.censor.side_effect = lambda texts: (["*"], [True]) if texts == ["a"] else (texts, [False])
            self.assertEqual(run.run(args, layers), 0)
            args.save_baseline, args.check = False, True
            detector.return_value.censor.side_effect = lambda texts: (texts, [False])
            self.assertEqual(run.run(args, layers), 1)
            failures = json.loads((run.RESULTS / "latest.json").read_text())["regressions"]
            self.assertIn("profane_spans.recall", failures["default.real.toxic_spans"])
            self.assertIn("family.leet.recall", failures["default.robustness.synthetic"])

    def test_more_masks_in_one_clean_message(self):
        detector = Mock()

        def result(text):
            detector.censor.return_value = ([text], [True])
            report = metrics.evaluate(detector, [("abc def", [], ["names"])])
            return {"fingerprint": "a", "quality": quality.snapshot(report)}

        self.assertEqual(quality.regressions(result("*** def"), result("*** ***")), ["total.fp", "names.fp"])

    def test_compares_before_rounding(self):
        values = dict(tp=1000000, fp=0, fn=0, clean=0, clean_flagged=0, overmasked=0, messages=1000000)
        old = {"fingerprint": "a", "quality": {"total": values, "tag": values}}
        for patch_values, expected in [
            (dict(fp=1), ["tag.precision", "tag.f1"]),
            (dict(tp=999999, fn=1), ["tag.recall", "tag.f1"]),
            (dict(messages=999999), ["tag.support"]),
            (dict(overmasked=1), ["tag.overmasked"]),
        ]:
            current = {"fingerprint": "a", "quality": {"total": values, "tag": {**values, **patch_values}}}
            self.assertEqual(quality.regressions(old, current), expected)
        self.assertEqual(quality.regressions(old, old), [])
        self.assertEqual(quality.regressions({}, old), ["missing_baseline"])
        self.assertEqual(quality.regressions(old, {**old, "fingerprint": "b"}), ["dataset_changed"])

    def test_check(self):
        args = Namespace(modes=["default"], only=["cases"], datasets=None, strict=True, save_baseline=True, check=False)
        layers = {"cases": {"neutral": (lambda: [("hi", [], ["chat"])], metrics.evaluate)}}
        with TemporaryDirectory() as folder, patch.object(run, "RESULTS", Path(folder)), \
                patch.object(run, "BASELINE", Path(folder, "baseline.json")), \
                patch.object(run, "Detector") as detector, patch("builtins.print"):
            detector.return_value.censor.return_value = (["hi"], [False])
            self.assertEqual(run.run(args, layers), 0)
            baseline = run.BASELINE.read_bytes()
            args.save_baseline, args.check = False, True
            self.assertEqual(run.run(args, layers), 0)
            detector.return_value.censor.return_value = (["**"], [True])
            self.assertEqual(run.run(args, layers), 1)
            self.assertEqual(run.BASELINE.read_bytes(), baseline)
            report = json.loads((run.RESULTS / "latest.json").read_text())
            self.assertEqual(report["regressions"]["default.cases.neutral"],
                             ["total.fp", "total.clean_flagged", "chat.fp", "chat.clean_flagged"])
            self.assertNotIn("errors", report["modes"]["default"]["cases"]["neutral"])


if __name__ == "__main__":
    unittest.main()
