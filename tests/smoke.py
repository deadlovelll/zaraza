"""Run against the installed wheel, with or without the files extra."""

import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from zaraza import ProfaneDetector


def check(files):
    detector = ProfaneDetector(lang="en", threads=2, batch_threads=3)
    assert (detector.threads, detector.batch_threads) == (2, 3)
    assert detector.censor("you fuck off") == "you **** off"
    assert detector.contains_profanity("sh1t")
    assert detector.censor_batch(["Moby Dick", "you dick"]) == ["Moby Dick", "you ****"]
    buf = bytearray(b"shit")
    assert detector.censor_inplace(buf) == 4 and buf == b"****"
    for attr in ("censor_file", "censor_files"):
        assert hasattr(detector, attr) == files
    if files:
        with TemporaryDirectory() as root:
            path = Path(root) / "message.txt"
            path.write_bytes(b"shit")
            assert detector.censor_file(path) == 4
            assert path.read_bytes() == b"****"
            path.write_bytes(b"shit")
            ok, error = detector.censor_files([path, path.with_name("missing")])
            assert ok is None and isinstance(error, FileNotFoundError)
            assert path.read_bytes() == b"****"


if __name__ == "__main__":
    check({"core": False, "files": True}[sys.argv[1]])
