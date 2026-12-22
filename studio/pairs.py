"""Local, pre-synchronized footage browser, independent of the detection dataset."""
import json
import cv2 as cv
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QVBoxLayout, QComboBox, QMessageBox

from .jobs import ROOT
from .library import reveal
from .widgets import label, button, line, pixmap

BASE = ROOT / "datasets/court-pairs"


def load_pairs():
    entries = []
    for row in json.loads((BASE / "pairs.json").read_text(encoding="utf8")):
        paths = [(BASE/row[k]).resolve() for k in ("A","B")]
        if (all(p.is_relative_to(BASE.resolve()) and p.is_file() for p in paths)
                and paths[0].parent == paths[1].parent
                and paths[0].parent.name == row["pair_id"]
                and [p.name for p in paths] == ["A.mp4","B.mp4"]):
            entries.append((row,paths))
    return entries


def choose_pair(parent):
    if parent.process:
        QMessageBox.information(parent,"正在导出","完成后就能切换素材。")
        return
    parent.preview.stop()
    try:
        entries = load_pairs()
    except (OSError, ValueError, KeyError, TypeError):
        entries = []
    if not entries:
        QMessageBox.information(parent,"未找到双机素材","可双击程序目录中的“获取双机研究样例.cmd”下载并处理 EPFL 研究样例，或导入自己的两路录像。")
        return
    dlg = QDialog(parent)
    dlg.setWindowTitle("逐帧 · 双机素材")
    v = QVBoxLayout(dlg)
    v.setContentsMargins(22,22,22,22)
    v.setSpacing(14)
    select = QComboBox()
    for r,_ in entries:
        name = "职业比赛" if r["event"]=="APIDIS" else "球队训练"
        tags = "    " + r["tags"] if r.get("tags") else ""
        select.addItem(f"{name}    {r['pair_id']}    ·    {r['time']}    ·    机位 {r['cam_A']} / {r['cam_B']}{tags}")
    v.addWidget(line(label(f"双机素材   ·   {len(entries)} 组","h2"),None,
                     button("同步预览全部  ↗",lambda: reveal(BASE/"index.html"),"flat")))
    v.addWidget(select)
    thumbs = [label("") for _ in "AB"]
    v.addWidget(line(*thumbs))
    def show():
        row,files = entries[select.currentIndex()]
        for item,file in zip(thumbs,files):
            video = cv.VideoCapture(str(file))
            video.set(cv.CAP_PROP_POS_FRAMES,125)
            ok,image = video.read()
            video.release()
            if ok:
                item.setPixmap(pixmap(image).scaled(310,226,Qt.KeepAspectRatio,Qt.SmoothTransformation))
            else:
                item.setText("文件无法预览")
    select.currentIndexChanged.connect(show)
    show()
    def step(k):
        select.setCurrentIndex((select.currentIndex()+k)%len(entries))
    v.addWidget(label("左侧为 A，右侧为 B。两路已按同一时间轴导出，无音轨。","muted"))
    v.addWidget(line(button("上一组",lambda:step(-1)),button("下一组",lambda:step(1)),None,
                     button("载入双机剪辑",dlg.accept,"action")))
    if dlg.exec() == QDialog.Accepted:
        row,files = entries[select.currentIndex()]
        parent.paths = files
        parent.seconds.setValue(row["seconds"])
        parent.offset.setText("0")
        parent.switch_mode(0)
        parent.state.setText(f"{row['pair_id']} 已载入    ·    无声同步片段，时差为 0 秒")
        parent.open_result.hide()
