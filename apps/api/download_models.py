"""Build-time downloads only. Use immutable model and tokenizer revisions."""

from pathlib import Path
from shutil import copyfileobj
from urllib.request import urlopen

MODELS = {
    "dense": (
        "Qdrant/bge-small-en-v1.5-onnx-Q",
        "aa8f8b060edb00e03bfdd08813a2949946c8ba55",
        [
            "config.json",
            "tokenizer.json",
            "tokenizer_config.json",
            "special_tokens_map.json",
            "vocab.txt",
            "model_optimized.onnx",
        ],
    ),
    "sparse": (
        "Qdrant/bm25",
        "22b8d2af71a76161e18dd432d2cee0eefa66e412",
        ["config.json", "english.txt"],
    ),
}

for directory, (model, revision, files) in MODELS.items():
    path = Path("/models", directory)
    path.mkdir(parents=True)
    for name in files:
        print(f"Fetching {directory}/{name}", flush=True)
        url = f"https://huggingface.co/{model}/resolve/{revision}/{name}"
        with urlopen(url, timeout=120) as response, (path / name).open("wb") as out:
            copyfileobj(response, out)
