"""Fetch the pinned basketball ONNX. Run from the project folder."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
from pathlib import Path
import sys
import time
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / ".deps"), str(ROOT)]
from models.basketball import URL, MODEL, DIGEST

SIZE = 35_902_341
CHUNK = 2 * 1024 * 1024


def block(start):
    end = min(start + CHUNK, SIZE)
    request = Request(URL, headers={"Range": f"bytes={start}-{end - 1}"})
    for retry in range(3):
        try:
            with urlopen(request, timeout=60) as response:
                expected = f"bytes {start}-{end - 1}/{SIZE}"
                if response.status != 206 or response.headers.get("Content-Range") != expected:
                    raise ValueError("Unexpected range response")
                data = response.read(end - start)
                if len(data) != end - start:
                    raise OSError(f"Incomplete block at {start}")
                return data
        except (OSError, ValueError):
            if retry == 2:
                raise
            time.sleep(1 + retry)


def fetch():
    if MODEL.exists():
        if hashlib.sha256(MODEL.read_bytes()).hexdigest() != DIGEST:
            raise FileExistsError(f"Existing file differs from the pinned model: {MODEL}")
        print("Already verified:", MODEL)
        return
    with ThreadPoolExecutor(4) as pool:
        data = b"".join(pool.map(block, range(0, SIZE, CHUNK)))
    if hashlib.sha256(data).hexdigest() != DIGEST:
        raise ValueError("Invalid SHA-256; model was not saved")
    with MODEL.open("xb") as f:
        f.write(data)
    print("Downloaded and verified:", MODEL)


if __name__ == "__main__":
    fetch()
