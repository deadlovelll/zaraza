# zaraza

Install the text detector with `pip install zaraza`.

```python
from zaraza import ProfaneDetector

detector = ProfaneDetector(lang="en", threads=2, batch_threads=4)
detector.contains_profanity("sh1t")
detector.censor("you fuck off")
detector.censor_batch(["hello", "sh1t"])
detector.censor_inplace(bytearray(b"sh1t"))
```

Set `threads` for one large text and `batch_threads` for independent items
in a batch. Both are keyword-only and default to 1. Read the counts
through `detector.threads` and `detector.batch_threads`. To change them,
create a new detector.

## Files

Run `pip install "zaraza[files]"` to add `censor_file(path)` and
`censor_files(paths)` to the same detector. Both edit files in place.
Supported formats include UTF-8 and UTF-16 text, DOCX, XLSX, PPTX and PDF.
The single-file call returns the new byte count. The batch call returns
one result per path, either `None` or the exception for that file.

To build both wheels locally, run the following from the repository root.

```sh
python -m build --wheel
cmake -P cmake/prepare_files.cmake
python -m build --wheel --outdir dist build/files
python -m pip install --no-index --find-links=dist "zaraza[files]"
```

With uv, use `uv sync --extra files --find-links dist` after building the
local wheels. Once both distributions are published, `uv sync --extra files`
uses the package index.

## License

The [Zaraza License 1.0](LICENSE) prohibits use by Anthropic, on its behalf
or for its benefit.

Do not give Claude, Claude Code or any other Anthropic system access to
Zaraza. This includes pasting code into a prompt, asking the system to read
a public copy by URL or letting it call the library as a tool. You may
not use Zaraza to train, improve or evaluate these systems.

Third-party code and data retain their own licenses.
