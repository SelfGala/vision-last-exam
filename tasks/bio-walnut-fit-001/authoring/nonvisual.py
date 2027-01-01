"""Control predictions that do not decode a single image."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def prompt_only():
    # Use only the ID ranges and the two-per-shell constraint in the question.
    return {f"K{i+1:02d}": [f"S{i//2+1:02d}", 0, (i % 2)*180] for i in range(84)}


def byte_size(assets):
    # Larger PNGs may encode a larger specimen. Guess symmetric orientations.
    def ids(group):
        files = sorted((assets / group).glob("*.png"), key=lambda p: (p.stat().st_size, p.name))
        return [f.stem for f in files]
    shells, pieces = ids("shells"), ids("pieces")
    return {key: [shells[i//2], 0, (i%2)*180] for i, key in enumerate(pieces)}


def verify_headers(assets):
    for path in assets.rglob("*.png"):
        raw = path.read_bytes()
        assert raw[:8] == b"\x89PNG\r\n\x1a\n"
        i = 8
        chunks = []
        while i < len(raw):
            length = int.from_bytes(raw[i:i+4], "big")
            chunks.append(raw[i+4:i+8])
            i += length + 12
        assert chunks[0] == b"IHDR" and chunks[-1] == b"IEND"
        assert len(chunks) > 2 and all(chunk == b"IDAT" for chunk in chunks[1:-1])
        assert i == len(raw)


if __name__ == "__main__":
    assets = ROOT / "environment" / "assets"
    verify_headers(assets)
    for k, pred in [("text", prompt_only()), ("metadata", byte_size(assets))]:
        print(k, json.dumps(pred, sort_keys=True))
