"""Restore the public model and EPFL samples needed for trial.py."""
from pathlib import Path
import hashlib
import urllib.request

root=Path(__file__).resolve().parent
def get(name,url,digest,limit):
    path=root/name
    path.parent.mkdir(exist_ok=True)
    if path.exists():
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise FileExistsError(f'Existing file has different checksum: {path}')
        return
    with urllib.request.urlopen(url,timeout=90) as resp:
        data=resp.read(limit)
    if hashlib.sha256(data).hexdigest()!=digest:
        raise ValueError(f'File integrity check failed: {name}')
    path.write_bytes(data)


if __name__=='__main__':
    get('yolox.onnx','https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/object_detection_yolox/object_detection_yolox_2022nov.onnx',
        'c5c2d13e59ae883e6af3b45daea64af4833a4951c92d116ec270d9ddbe998063',35858002)
    import sys
    if "--model-only" in sys.argv:
        sys.exit(0)
    for i,h in enumerate(['e83ff21b4ae12d154ea9fa4b392ef0692cbeE6deb8b868dc5b9d45b5c31a4d44',
                          '487c998a085e5db84d234745a12dc324ad14de72e15d96ed8f784c44cd12e5ef']):
        get(f'media/c{i}.avi',f'https://documents.epfl.ch/groups/c/cv/cvlab-pom-video2/www/match5-c{i}.avi',h.lower(),9*1024*1024)
