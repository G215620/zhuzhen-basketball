"""Optional research-only EPFL Basketball sample builder. Run from the project root."""
from pathlib import Path
import hashlib
import subprocess
import sys
import urllib.request
import shutil

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "datasets/court-pairs-source/raw"
HASHES = (
    "b592cfca18ed14118a9c33d21ba019317fb2d10f8a759cc9c948a12d7fec6ce1",
    "db3f91f3e683b15c8aecd66d725f9e1e5520685bffe824c92f22ab168e611a0e",
    "91ce9b8f9402aae1c2fe4132a91df05ecee2f1d7b44f862176156c9ad35788c0",
    "269cefaef4d0e478fd3213f071131704b2e6af98698e64a6d436f2c0fa9070df",
)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    if (ROOT / "datasets/court-pairs/pairs.json").exists():
        print("已有双机素材清单，保留本地库。")
        return
    RAW.mkdir(exist_ok=True, parents=True)
    for camera, expected in enumerate(HASHES):
        file = RAW / f"match5-c{camera}.avi"
        print(f"读取 EPFL 机位 {camera + 1} / 4", flush=True)
        if file.exists():
            if digest(file) != expected:
                raise ValueError(f"本地原片校验不通过，已保留文件 {file}")
            continue
        part = file.with_suffix(".avi.partial")
        url = "https://documents.epfl.ch/groups/c/cv/cvlab-pom-video2/www/" + file.name
        with urllib.request.urlopen(url, timeout=120) as response, part.open("wb") as out:
            shutil.copyfileobj(response, out)
        if digest(part) != expected:
            raise ValueError("下载未通过校验，请重试。")
        part.replace(file)
    for args in (["tools/build_pairs.py", "ep"], ["tools/index_pairs.py"]):
        subprocess.run([sys.executable, "-X", "utf8", "-u", *args], cwd=ROOT, check=True)
    print("请重新打开逐帧并点击“双机素材”。")


if __name__ == "__main__":
    main()
