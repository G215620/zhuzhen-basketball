"""Build a match-disjoint YOLO dataset from the pinned, unmodified public archive."""
import hashlib
import json
import math
from pathlib import Path
from collections import Counter
import zipfile
import os
import tempfile
import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "datasets"
ARCHIVE = DATA / "raw/ebard.zip"
DIGEST = "c14766929f0c2a536c1a06fdd770b5295122de2b98070fd3bd918040f462ae96"
SOURCE = "https://www.kaggle.com/datasets/ilkinalis/ebard-basketball-detection"
NAMES = ["basketball", "hoop", "player", "referee"]
SPLITS = ("train", "val", "test")


def game_of(name):
    prefix, frame = Path(name).stem.rsplit("_", 1)
    game = prefix.rsplit("-", 1)[1]
    if not game.isdigit() or not frame.isdigit():
        raise ValueError(f"Bad match/frame id: {name}")
    return game


def partition(files):
    # Stable ordering independent of archive order, OS and Python hash seed.
    games = sorted({game_of(p) for p in files},
                   key=lambda key: hashlib.sha256(("vc-v1/" + key).encode()).digest())
    n = len(games)
    if n < 3:
        raise ValueError("Need at least three games")
    held = max(1, round(n * 0.1))
    return {g: ("test" if i < held else "val" if i < 2*held else "train")
            for i, g in enumerate(games)}


def clean(line):
    key, *vals = line.split()
    label = int(key)
    x, y, w, h = map(float, vals)
    if label not in range(len(NAMES)) or not all(map(math.isfinite, (x,y,w,h))):
        raise ValueError(line)
    left, top = max(0., x-w/2), max(0., y-h/2)
    right, bottom = min(1., x+w/2), min(1., y+h/2)
    if left >= right or top >= bottom:
        return None, "invalid"
    clipped = min(x-w/2,y-h/2,1-x-w/2,1-y-h/2) < -1e-9
    return (label, (left+right)/2, (top+bottom)/2, right-left, bottom-top), ("clipped" if clipped else "ok")


def dump(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


def build(archive, out, target):
    with archive.open("rb") as handle:
        if hashlib.file_digest(handle, "sha256").hexdigest() != DIGEST:
            raise ValueError("E-BARD archive mismatch")
    seen, manifest, corrections = set(), [], []
    counts = {split: Counter() for split in SPLITS}
    for split in SPLITS:
        for sub in ("images", "labels"):
            (out/sub/split).mkdir(parents=True)
    with zipfile.ZipFile(archive) as z:
        files = sorted(k for k in z.namelist() if k.endswith(".jpg"))
        groups = partition(files)
        for key in files:
            game = game_of(key)
            split = groups[game]
            image = z.read(key)
            digest = hashlib.sha256(image).hexdigest()
            if digest in seen:
                corrections.append([key, 0, "duplicate image"])
                continue
            seen.add(digest)
            name = Path(key).stem
            img = cv2.imdecode(np.frombuffer(image, np.uint8), cv2.IMREAD_COLOR)
            if img is None:
                raise ValueError(key)
            data = z.read(key.replace("/images/", "/labels/")[:-4] + ".txt")
            lines = []
            for i, line in enumerate(data.decode().splitlines(), 1):
                box, op = clean(line)
                if op != "ok":
                    corrections.append([key, i, op])
                if box is not None:
                    idx, *coords = box
                    lines.append(str(idx)+" "+" ".join(f"{v:.10f}" for v in coords)+"\n")
                    counts[split][NAMES[idx]] += 1
            path = out/"images"/split/(name+".jpg")
            with path.open("xb") as f:
                f.write(image)
            (out/"labels"/split/(name+".txt")).write_text("".join(lines), encoding="ascii")
            manifest.append(dict(split=split, game=game, name=name, source=key, sha256=digest,
                                 width=img.shape[1], height=img.shape[0], boxes=len(lines)))
    meta = dict(source=SOURCE, archive_sha256=DIGEST, version="game-v1", classes=NAMES,
                games=groups, counts=counts, frames=dict(Counter(r["split"] for r in manifest)),
                edits=corrections, images=len(manifest), boxes=sum(m["boxes"] for m in manifest))
    dump(out/"summary.json", meta)
    dump(out/"frames.json", manifest)
    config = ("# E-BARD / local research split by game. See summary.json\npath: " +
              json.dumps(target.as_posix(), ensure_ascii=False)+"\n" +
              "".join(f"{s}: images/{s}\n" for s in SPLITS) + "names:\n" +
              "".join(f"  {i}: {v}\n" for i,v in enumerate(NAMES)))
    (out/"data.yaml").write_text(config, encoding="utf8")
    print("Frames:", meta["frames"], "boxes:", meta["boxes"], counts, "edits:", corrections[:12])


def main():
    target = DATA / "ebard-v1"
    if target.exists():
        print("Already built. Preserving existing data:", target)
        return
    with tempfile.TemporaryDirectory(dir=DATA) as tmp:
        stage = Path(tmp)/"data"
        build(ARCHIVE, stage, target)
        os.rename(stage, target)


if __name__ == "__main__":
    main()
