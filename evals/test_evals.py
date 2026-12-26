import json
import unittest
from argparse import Namespace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

if __package__:
    from . import metrics, run, sources
else:
    import metrics
    import run
    import sources


def evaluate(*cases):
    texts, outputs = zip(*cases)
    detector = Mock()
    detector.censor.return_value = (outputs, [t[0] != out for t, out in cases])
    return metrics.evaluate(detector, texts)


class Metrics(unittest.TestCase):
    def test_fragment_categories(self):
        hide = [{"start": 0, "end": 4, "tags": ["profanity"]},
                {"start": 5, "end": 8, "tags": ["acronym"]}]
        item = ("shit wtf", hide, ["profanity", "acronym"])
        report = evaluate((item, "**** wtf"))
        self.assertEqual(report["spans"], metrics.prf(1, 0, 1))
        profanity, acronym = (report["by_tag"][name] for name in item[2])
        self.assertEqual(profanity["spans"], metrics.prf(1, 0, 0))
        self.assertEqual(profanity["characters"], metrics.prf(4, 0, 0))
        self.assertEqual(acronym["spans"], metrics.prf(0, 0, 1))
        self.assertEqual(acronym["messages"], metrics.prf(0, 0, 1))
        self.assertEqual(acronym["characters"], metrics.prf(0, 0, 3))

    def test_keep_in_positive(self):
        item = ("shit idiot", [{"start": 0, "end": 4, "tags": ["profanity"]}],
                ["profanity", "insult"], [{"start": 5, "end": 10, "tags": ["insult"]}])
        good = evaluate((item, "**** idiot"))
        bad = evaluate((item, "**** *****"))
        self.assertEqual(good["by_tag"]["profanity"], bad["by_tag"]["profanity"])
        self.assertEqual(good["by_tag"]["insult"]["spans"], metrics.prf(0, 0, 0))
        self.assertEqual(bad["by_tag"]["insult"]["spans"], metrics.prf(0, 1, 0))
        self.assertEqual(bad["by_tag"]["insult"]["counts"]["clean_flagged"], 1)
        self.assertEqual(bad["spans"], metrics.prf(1, 1, 0))

    def test_multitag_fragment(self):
        item = ("sh1t", [{"start": 0, "end": 4, "tags": ["disguised", "profanity"]}],
                ["disguised", "profanity"])
        report = evaluate((item, "****"))
        self.assertEqual(report["spans"]["tp"], 1)
        for tag in item[2]:
            self.assertEqual(report["by_tag"][tag]["spans"]["tp"], 1)

    def test_fragment_boundary_and_unmatched(self):
        item = ("shit! wtf ok", [{"start": 0, "end": 4, "tags": ["profanity"]},
                                 {"start": 6, "end": 9, "tags": ["acronym"]}],
                ["profanity", "acronym"])
        report = evaluate((item, "***** *** **"))
        self.assertEqual(report["spans"], metrics.prf(1, 2, 1))
        self.assertEqual(report["by_tag"]["profanity"]["spans"], metrics.prf(0, 1, 1))
        self.assertEqual(report["by_tag"]["acronym"]["spans"], metrics.prf(1, 0, 0))
        self.assertEqual(report["by_tag"]["profanity"]["characters"], metrics.prf(4, 1, 0))

    def test_adjacent_categories(self):
        hide = [{"start": 0, "end": 4, "tags": ["profanity"]},
                {"start": 4, "end": 7, "tags": ["acronym"]}]
        report = evaluate((("shitwtf", hide, ["profanity", "acronym"]), "*******"))
        self.assertEqual(report["exact_messages_pct"], 100)
        for group in report["by_tag"].values():
            self.assertEqual(group["spans"], metrics.prf(1, 0, 0))

    def test_fragment_validation(self):
        with self.assertRaisesRegex(metrics.Unaligned, "missing_span_tags"):
            metrics.annotations("shit wtf", ["shit", "wtf"], ["profanity", "acronym"])
        span = {"start": 0, "end": 4, "tags": ["profanity"]}
        with self.assertRaisesRegex(metrics.Unaligned, "invalid_range"):
            metrics.annotations("shit", [span], ["profanity"], [span])
        self.assertFalse(sources.valid_fragment(span, ["acronym"], 4))
        self.assertFalse(sources.valid_fragment(span, ["profanity"], 3))
        self.assertFalse(sources.valid_fragment("shit", ["profanity", "acronym"], 4))

    def test_extra_in_positive(self):
        result = evaluate((("Shit. A cockroach.", ["Shit"], ["mixed"]), "****. A *********."))
        self.assertEqual(result["spans"], metrics.prf(1, 1, 0))
        self.assertEqual(result["characters"], metrics.prf(4, 9, 0))
        self.assertEqual(result["positive_overmasked_pct"], 100)
        self.assertEqual(result["by_tag"]["mixed"]["exact_messages_pct"], 0)

    def test_repeated(self):
        for output in ("**** shit", "shit ****"):
            result = evaluate((("shit shit", ["shit", "shit"], []), output))
            self.assertEqual(result["spans"], metrics.prf(1, 0, 1))
            self.assertEqual(result["positive_incomplete_pct"], 100)

    def test_substring(self):
        self.assertEqual(metrics.target_spans("class ass", ["ass"]), {(6, 9)})
        self.assertEqual(metrics.target_spans("asshole ass", ["ass", "asshole"]), {(0, 7), (8, 11)})

    def test_partial(self):
        result = evaluate((("shit", ["shit"], []), "sh**"))
        self.assertEqual(result["spans"], metrics.prf(0, 1, 1))
        self.assertEqual(result["characters"], metrics.prf(2, 0, 2))
        self.assertEqual(result["counts"]["partial"], 1)

    def test_boundary(self):
        result = evaluate((("shit!", ["shit"], []), "*****"))
        self.assertEqual(result["spans"], metrics.prf(0, 1, 1))
        self.assertEqual(result["characters"], metrics.prf(4, 1, 0))
        self.assertEqual(result["positive_overmasked_pct"], 100)

    def test_disjoint_and_explicit(self):
        result = evaluate((("a a", [[2, 3]], []), "a *"))
        self.assertEqual(result["spans"], metrics.prf(1, 0, 0))
        with self.assertRaises(metrics.Unaligned):
            metrics.target_spans("word", [[0, 2], [1, 4]])

    def test_invalid_labels(self):
        result = evaluate(
            (("a a", ["a"], []), "a *"),
            (("word", ["missing"], []), "word"),
            (("hi", [], []), "hi"),
        )
        self.assertEqual(result["unaligned"], {"ambiguous": 1, "missing": 1})
        self.assertEqual(result["counts"]["messages"], 1)
        self.assertIsNone(result["spans"]["f1_pct"])

    def test_masked_and_adjacent(self):
        for word, hide in (("f*ck", ["f*ck"]), ("f***", ["f***"]), ("shit*shit", ["shit", "shit"])):
            result = evaluate(((word, hide, []), "*" * len(word)))
            self.assertEqual(result["spans"], metrics.prf(1, 0, 0))
            self.assertEqual(result["characters"]["tp"], len(word.replace("*", "")))

    def test_phrase(self):
        result = evaluate((("kill yourself", ["kill yourself"], []), "**** ********"))
        self.assertEqual(result["spans"], metrics.prf(1, 0, 0))
        result = evaluate((("kill yourself", ["kill yourself"], []), "kill ********"))
        self.assertEqual(result["spans"], metrics.prf(0, 1, 1))

    def test_unicode(self):
        text = "f sh\u200bit sh"
        self.assertEqual(metrics.censored_positions(text, "f **** sh"), set(range(2, 7)))
        self.assertEqual(metrics.censored_positions("€ sh\u200bit 🌍 shit", "€ **** 🌍 ****"),
                         set(range(2, 7)) | set(range(10, 14)))

    def test_invalid_output(self):
        for output in ("xxxx", "", "x***"):
            with self.assertRaises(ValueError):
                metrics.censored_positions("shit", output)

    def test_clean(self):
        result = evaluate((("a", [], []), "a"), (("b", [], []), "*"))
        self.assertEqual(result["clean_flagged_per_10k"], 5000)
        self.assertEqual(result["spans"], metrics.prf(0, 1, 0))


class Runner(unittest.TestCase):
    def test_batch_equality(self):
        detector = run.Detector.__new__(run.Detector)
        detector.detector = Mock()
        detector.detector.censor_batch.side_effect = lambda texts: [s.encode().decode() for s in texts]
        self.assertEqual(detector.censor(["unchanged"])[1], [False])

    def test_labels(self):
        rows = [{"row": 0, "text": "first"}, {"row": 1, "text": "second"}]
        with TemporaryDirectory() as folder, patch.object(sources, "ROOT", Path(folder)), \
                patch.object(sources, "corpus", return_value=rows):
            labels = Path(folder, "labels")
            labels.mkdir()
            row = json.dumps({"row": 1, "hide": ["second"], "tags": []}) + "\n"
            (labels / "youtube.jsonl").write_text(row)
            (labels / "youtube_dev.jsonl").write_text('{"row":0,"hide":[],"tags":[]}\n')
            self.assertEqual(sources.load_labelled("youtube"), [("second", ["second"], [], [])])
            rows.pop()
            with self.assertRaisesRegex(ValueError, "row mismatch"):
                sources.load_labelled("youtube")
            (labels / "youtube_dev.jsonl").write_text(row)
            with self.assertRaisesRegex(ValueError, "duplicate row"):
                sources.load_labelled("youtube")

    def test_paired(self):
        old = {"scores": {"f1": 60}, "fingerprint": "abc", "errors": [1, 2, 3]}
        new = {"scores": {"f1": 61}, "fingerprint": "abc", "errors": [3]}
        self.assertEqual(run.compare(old, new), {"delta": {"f1": 1}, "fixed": 2, "broken": 0, "p": 0.5})
        self.assertEqual(run.compare(old, {**new, "fingerprint": "changed"}), {})

    def test_isolated_baseline(self):
        layers = {"real": {"twitch": (lambda: [("hi", [], [])], metrics.evaluate)}}
        args = Namespace(modes=["default"], only=["real"], datasets=None, strict=True, save_baseline=True)
        with TemporaryDirectory() as folder, patch.object(run, "RESULTS", Path(folder)), \
                patch.object(run, "BASELINE", Path(folder, "baseline.json")), \
                patch.object(run, "Detector") as detector, patch("builtins.print"):
            detector.return_value.censor.return_value = (["**"], [True])
            self.assertEqual(run.run(args, layers), 0)
            saved = run.BASELINE.read_bytes()
            self.assertNotIn("errors", json.loads(saved)["datasets"]["default.real.twitch"])
            args.save_baseline = False
            detector.return_value.censor.return_value = (["hi"], [False])
            self.assertEqual(run.run(args, layers), 0)
            result = json.loads((run.RESULTS / "latest.json").read_text())["modes"]["default"]["real"]["twitch"]
            self.assertEqual(result["baseline"]["delta"]["exact_pct"], 100)
            self.assertNotIn("errors", result)
            args.save_baseline = True
            layers["real"]["reddit"] = (Mock(side_effect=FileNotFoundError()), metrics.evaluate)
            self.assertEqual(run.run(args, layers), 1)
            self.assertEqual(saved, run.BASELINE.read_bytes())


if __name__ == "__main__":
    unittest.main()
