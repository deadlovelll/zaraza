"""Find and censor profanity in text. Install zaraza[files] for document support."""

from importlib.util import find_spec

if find_spec("_zaraza_files") is None:
    from _zaraza import ProfaneDetector
else:
    from _zaraza_files import ProfaneDetector

__all__ = ["ProfaneDetector"]
