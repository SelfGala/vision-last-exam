"""File names and numeric sidecars only. No image is opened."""
import csv
import json
from pathlib import Path


def metadata_only(assets):
    if (assets / "motion").exists():
        # Give the baseline full command data, including duration and the peak vertical load.
        def signature(path):
            with path.open(encoding="utf-8") as f:
                a = [list(map(float, row)) for row in list(csv.reader(f))[1:]]
            return a[-1][0], max(abs(b[-1]) for b in a)

        ids = [f.stem for f in sorted((assets / "motion").glob("*.csv"), key=lambda f:(signature(f), f.stem))]
        ans = {}
        for side in "LR":
            paths = sorted((assets / "strips").glob(side+"*.png"), key=lambda p:(p.stat().st_size,p.name))
            ans.update({f.stem:k for f,k in zip(paths, ids)})
        return ans
    if (assets / "indexes.json").exists():
        idx = json.loads((assets / "indexes.json").read_text(encoding="utf-8"))
        n = idx["slots"]
        known = {round(n*x/360) for x in idx["calibration"].values()}
        slots = sorted(set(range(n))-known)
        keys = sorted(idx["queries"],key=lambda k:((assets / "views" / (k+".png")).stat().st_size,k))
        return {k:round(360*j/n,2) for k,j in zip(keys, slots)}

    def lengths(k):
        return sum((assets / f"{k}_{s}.png").stat().st_size for s in "AB")

    def bank(side):
        return sorted([p.name.split("_")[0] for p in assets.glob(side+"??_A.png")], key=lambda k:(lengths(k),k))
    return dict(zip(bank("L"), bank("R")))


if __name__ == "__main__":
    print(json.dumps(metadata_only(Path(__file__).resolve().parents[1] / "environment" / "assets")))
