"""PyCharm: run this file. The checkout's interpreter works from any cwd."""
from pathlib import Path
import os
import sys
import subprocess

ROOT = Path(__file__).resolve().parent


def main():
    # PyCharm may still be configured with the global interpreter on first open.
    venv = ROOT / ".venv"
    if os.name == "nt":
        exe = "pythonw.exe" if Path(sys.executable).stem.lower() == "pythonw" else "python.exe"
        local = ROOT / "runtime" / exe
        if not local.is_file():
            local = venv / "Scripts" / exe
    else:
        local = venv / "bin" / "python"
    if local.is_file() and Path(sys.executable).resolve() != local.resolve():
        return subprocess.call([str(local), str(ROOT / "main.py"), *sys.argv[1:]], cwd=ROOT)
    os.chdir(ROOT)
    try:
        from studio.window import run
        if sys.argv[1:] == ["--check"]:
            import cv2
            import imageio_ffmpeg
            from studio.jobs import MODEL
            print(f"Python: {sys.executable} | OpenCV: {cv2.__version__} | "
                  f"FFmpeg: {imageio_ffmpeg.get_ffmpeg_version()}")
            files = [MODEL, ROOT / "yolox.onnx", ROOT / "assets/mark.svg"]
            missing = [str(path) for path in files if not path.is_file()]
            if missing:
                print("Missing:", missing)
                return 1
            return 0
    except ImportError as exc:
        msg = f"界面依赖未就绪：{exc}\n请使用项目 .venv，或安装 requirements.txt。"
        if os.name == "nt":
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, msg, '逐帧 VisionCourt', 16)
        else:
            print(msg, file=sys.stderr)
        return 1
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
