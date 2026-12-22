"""Validation and subprocess contract for the three offline workflows."""
import os
import sys
import json
import math
import subprocess
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
SCRIPTS = ("director.py", "stabilize.py", "shots.py")
MODES = ("双机剪辑", "单机防抖", "投篮候选")
MODEL = ROOT / "models/yolox_s_basketball_800.onnx"


def export_error(log):
    if "音频同步不可靠" in log:
        return "两路声音无法可靠对齐。找同一次拍球或哨声，将 B 的时间减去 A 的时间，填入时差后重试。"
    if "没有可解码的重叠片段" in log:
        return "没有共同画面，请检查时差正负号和录像长度。"
    if MODEL.name in log:
        return "篮球专项权重缺失或校验失败，请运行 models/download.py。"
    if "yolox.onnx" in log:
        return "缺少通用模型，请运行 fetch_samples.py。"
    if "ModuleNotFoundError" in log:
        return "运行环境缺少依赖。请用项目的 main.py 启动。"
    return log.strip()[-350:] or "处理进程意外结束，详情请查看任务日志。"


@dataclass(frozen=True)
class Job:
    mode: int
    a: Path
    b: Path
    seconds: int
    offset: str = ""
    basketball: bool = True

    def command(self, dest):
        if self.mode not in range(len(SCRIPTS)) or not 1 <= self.seconds <= 120:
            raise ValueError("分析长度须在 1 至 120 秒之间。")
        paths = [self.a, self.b] if self.mode == 0 else [self.a]
        for i, path in enumerate(paths):
            if not path.is_file():
                raise ValueError(f"请为机位 {'AB'[i]} 选择有效视频。")
        cmd = [sys.executable, "-X", "utf8", "-B", "-u", str(ROOT / SCRIPTS[self.mode]),
               *map(str, paths), str(dest), "--seconds", str(self.seconds)]
        if self.mode == 0:
            if self.a.samefile(self.b):
                raise ValueError("两个机位不能使用同一文件。只有一段录像时，请选择单机模式。")
            if self.basketball:
                cmd.append("--basketball")
            if self.offset.strip():
                try:
                    d = float(self.offset)
                except ValueError:
                    d = math.inf
                if not abs(d) < 86400:
                    raise ValueError("时差请填写有效秒数，留空可自动同步。")
                cmd.extend(["--offset", str(d)])
            if any(path.parent == ROOT / "trial_inputs" for path in paths):
                cmd.extend(["--note", "测试素材含人工扰动，不能代表真实手持双机表现。"])
        return cmd

    def start(self, device=""):
        dest = RESULTS / datetime.now().strftime("run_%Y%m%d_%H%M%S_%f")
        cmd = self.command(dest)
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        if device == "cpu":
            env["COURT_BACKEND"] = "cpu"
        elif device:
            env.update(COURT_DML_ID=device, COURT_BACKEND="auto")
        dest.mkdir(parents=True)
        with (dest / "run.log").open("wb") as log:
            proc = subprocess.Popen(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
                                    env=env, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return proc, dest


def result(folder):
    """Return (type, media, output, detail). Empty shot reports are valid results."""
    if (folder / "index.html").is_file() and (folder / "director.mp4").is_file():
        data = json.loads((folder / "report.json").read_text(encoding="utf8"))
        info = f"{data['duration']:g} 秒   ·   {len(data['cuts']) - 1} 次切镜"
        return MODES[0], folder / "director.mp4", folder / "index.html", info
    if (folder / "compare.mp4").is_file() and (folder / "stability.json").is_file():
        return MODES[1], folder / "compare.mp4", folder / "compare.mp4", "原片与防抖对照"
    if (folder / "shots.json").is_file():
        items = sorted(folder.glob("shot_*.mp4"))
        return MODES[2], items[0] if items else None, folder, f"{len(items)} 段候选 · 需复核"
    return None


def history():
    for folder in sorted(RESULTS.glob("run_*"), reverse=True):
        try:
            item = result(folder)
        except (OSError, ValueError, KeyError, TypeError):
            continue
        if item:
            yield folder, item
