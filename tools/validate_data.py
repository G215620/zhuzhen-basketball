"""Independent checks on every local YOLO row and every clip used in the viewer."""
import hashlib
import json
import math
from collections import Counter
from pathlib import Path
import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "datasets"


def check(ok, text):
    if not ok:
        raise ValueError(text)


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def validate():
    base = DATA/"ebard-v1"
    meta = read(base/"summary.json")
    rows = read(base/"frames.json")
    seen, games, count = set(), {}, Counter()
    for row in rows:
        split, name = row["split"], row["name"]
        check(split in ("train","val","test"),name)
        game = name.split("_")[0].split("-")[-1]
        check(game == row["game"] and games.setdefault(game, split) == split, f"split leakage: {game}")
        raw = (base/"images"/split/(name+".jpg")).read_bytes()
        sha = hashlib.sha256(raw).hexdigest()
        check(sha == row["sha256"] and sha not in seen, name)
        seen.add(sha)
        im = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
        check(im is not None and im.shape[:2] == (row["height"],row["width"]), name)
        boxes = (base/"labels"/split/(name+".txt")).read_text().splitlines()
        check(len(boxes)==row["boxes"], name)
        for box in boxes:
            cls,*v = box.split()
            x,y,w,h = map(float,v)
            check(cls in {"0","1","2","3"} and all(math.isfinite(f) for f in (x,y,w,h)), box)
            check(min(w,h)>0 and min(x-w/2,y-h/2,1-x-w/2,1-y-h/2)>=-1e-8, box)
            count[split,meta["classes"][int(cls)]] += 1
    for split in ("train","val","test"):
        check(sum(r["split"]==split for r in rows) == meta["frames"][split], split)
        for folder,ext in [("images","*.jpg"),("labels","*.txt")]:
            check(len(list((base/folder/split).glob(ext))) == meta["frames"][split], folder)
        for key, value in meta["counts"][split].items():
            check(count[split,key]==value, key)
    check(games==meta["games"] and sum(count.values())==meta["boxes"], "summary")
    clips = {}
    for item in read(ROOT/"assets/footage.json"):
        path = DATA/"footage"/item["file"]
        check(hashlib.sha256(path.read_bytes()).hexdigest()==item["sha256"], path.name)
        cap = cv2.VideoCapture(str(path))
        frames = 0
        while cap.read()[0]:
            frames += 1
        clips[path.name] = frames
        cap.release()
    events = read(ROOT/"assets/events.json")
    for row in events:
        check(0 <= row["start"] <= row["frame"] <= row["end"] < clips[row["file"]],row)
    print(dict(games=dict(Counter(games.values())), images=len(seen), boxes=sum(count.values()),
               video_files=len(clips), events=len(events)))


if __name__ == "__main__":
    validate()
