"""Compare the direction of the shape effect in the authors' experiment table."""

from collections import defaultdict
import hashlib
from pathlib import Path
import sys

import h5py


def main(path):
    # Verify the original Zenodo download and read only its numeric data blocks.
    data = path.read_bytes()
    assert hashlib.sha256(data).hexdigest() == (
        "a0ae0487021357e7205eb6fae140439b245bb5682f845beae5ba38fbdafc6095"
    )
    pairs = defaultdict(dict)
    with h5py.File(path, "r") as archive:
        group = archive["expdata"]
        names = [b.decode() for b in group["block1_items"][:]]
        assert list(group["block2_items"][:]) == [b"g"]
        for entry, values, g in zip(group["axis1"][:], group["block1_values"][:],
                                    group["block2_values"][:, 0], strict=True):
            recipe = entry.decode().removesuffix("_g")
            row = dict(zip(names, values, strict=True))
            # Both listed radii enter symmetrically. The result is dimensionless.
            ratio = row["height"] / (row["rmin"] + row["rmax"])
            assert g in (0, 1) and g not in pairs[recipe]
            pairs[recipe][int(g)] = ratio

    gaps = []
    for setup, pair in sorted(pairs.items()):
        if len(pair) == 1:
            print(setup, "single condition")
            continue
        print(setup, f"flight {pair[0]:.5f}, ground {pair[1]:.5f}")
        gaps.append(pair[0] - pair[1])
    print(f"Flight higher in {sum(d > 0 for d in gaps)}/{len(gaps)} matched settings.")
    assert len(gaps) == 17 and min(gaps) > 0


if __name__ == "__main__":
    main(Path(sys.argv[1]))
