import unittest
from unittest.mock import Mock, patch

if __package__:
    from . import diagnostics, quality
    from .metrics import prf, rate
else:
    import diagnostics
    import quality
    from metrics import prf, rate


def snapshot(report):
    return {"fingerprint": "test", "quality": quality.snapshot(report)}


def batch(*flags):
    return ["*" if flag else "a" for flag in flags], flags


def synthetic(positive, negative, known=()):
    variants = [
        {"variant": str(i), "technique": f"{i % 2}/mask"} for i in range(len(positive))
    ]
    benign = [{"text": "a"} for _ in negative]
    detector = Mock()
    detector.censor.side_effect = [batch(*positive), batch(*negative)]
    with patch.object(diagnostics, "spellings", return_value=known):
        return diagnostics.synthetic(detector, (variants, benign))


class Synthetic(unittest.TestCase):
    def test_family(self):
        old = synthetic([True, False, True], [False])
        new = synthetic([False, True, True], [False])
        self.assertEqual(old["messages"], new["messages"])
        self.assertEqual(old["by_family"]["flagged"], {"0": 2, "1": 0})
        self.assertEqual(quality.regressions(snapshot(old), snapshot(new)), ["family.0.recall"])

    def test_spelling_changes(self):
        old = synthetic([True, False], [False])
        new = synthetic([True, False], [False], known=["0"])
        self.assertNotEqual(old["by_spelling"], new["by_spelling"])
        self.assertEqual(quality.regressions(snapshot(old), snapshot(new)), [])

    def test_benign(self):
        old = synthetic([True, False, False], [True, False])
        new = synthetic([True, True, True], [True, True])
        self.assertEqual(quality.regressions(snapshot(old), snapshot(new)), ["messages.fp"])

    def test_exact_counts(self):
        def result(n):
            return snapshot({
                "messages": prf(n, 1, 1000000 - n),
                "counts": {"benign": 10},
                "by_family": {"flagged": {"leet": n}, "counts": {"leet": 1000000}},
            })

        self.assertEqual(rate(999999, 1000000), rate(1000000, 1000000))
        self.assertEqual(quality.regressions(result(1000000), result(999999)), [
            "messages.precision", "messages.recall", "messages.f1", "family.leet.recall",
        ])

    def test_zero(self):
        report = synthetic([], [])
        self.assertIsNone(report["benign_flagged_per_10k"])
        self.assertIsNone(report["messages"]["precision_pct"])
        self.assertEqual(quality.regressions(snapshot(report), snapshot(report)), [])
        old = snapshot(synthetic([True], []))
        new = snapshot(synthetic([False], []))
        self.assertIn("messages.recall", quality.regressions(old, new))

    def test_size(self):
        detector = Mock()
        detector.censor.side_effect = [batch(True), (["a"], [])]
        with self.assertRaisesRegex(ValueError, "batch size"):
            diagnostics.synthetic(detector, ([{"variant": "v", "technique": "leet"}], [{"text": "a"}]))


class ToxicSpans(unittest.TestCase):
    def result(self, output):
        detector = Mock()
        detector.censor.return_value = ([output], [output != "abc def"])
        return diagnostics.toxic_spans(detector, [("abc def", {0, 1, 2}, {0, 1, 2, 4})])

    def test_partial(self):
        old, new = self.result("*** def"), self.result("**c def")
        self.assertEqual(new["profane_spans"], prf(0, 1, 1))
        self.assertEqual(new["profane_characters"], prf(2, 0, 1))
        self.assertEqual(quality.regressions(snapshot(old), snapshot(new)), [
            "profane_spans.precision", "profane_spans.recall", "profane_spans.f1", "profane_spans.fp",
            "profane_characters.recall", "profane_characters.f1",
        ])

    def test_outside(self):
        old, new = self.result("*** *ef"), self.result("*** d*f")
        self.assertEqual(new["counts"], {"outside": 1, "censored": 4})
        self.assertEqual(new["censored_outside_annotations_pct"], 25)
        self.assertEqual(quality.regressions(snapshot(old), snapshot(new)),
                         ["profane_characters.censored_outside_annotations_pct"])

    def test_exact_ratio(self):
        def result(n):
            return snapshot({
                "profane_spans": prf(1, 0, 0),
                "profane_characters": prf(1, n - 1, 0),
                "counts": {"outside": 1, "censored": n},
                "censored_outside_annotations_pct": rate(1, n),
            })

        self.assertEqual(rate(1, 1000000), rate(1, 999999))
        self.assertEqual(quality.regressions(result(1000000), result(999999)),
                         ["profane_characters.censored_outside_annotations_pct"])

    def test_zero(self):
        old, new = self.result("abc def"), self.result("abc ***")
        self.assertIsNone(old["censored_outside_annotations_pct"])
        self.assertEqual(quality.regressions(snapshot(old), snapshot(old)), [])
        self.assertIn("profane_characters.censored_outside_annotations_pct",
                      quality.regressions(snapshot(old), snapshot(new)))

    def test_size(self):
        detector = Mock()
        detector.censor.return_value = ([], [False])
        with self.assertRaisesRegex(ValueError, "batch size"):
            diagnostics.toxic_spans(detector, [("abc", set(), set())])


if __name__ == "__main__":
    unittest.main()
