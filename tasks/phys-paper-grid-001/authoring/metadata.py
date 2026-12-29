"""A non-visual control using the measured reference pose alone."""
import json
from pathlib import Path


def predict(root):
    ref = json.loads((root / "calibration.json").read_text())["reference_xyz"]
    return {f"Q{i:02d}_r{r}_c{c}": ref[r][c]
            for i in range(1, 21) for r in (3, 6, 9) for c in (3, 7, 11)}


if __name__ == "__main__":
    print(json.dumps(predict(Path(__file__).resolve().parents[1] / "environment" / "assets")))
