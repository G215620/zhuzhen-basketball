"""Browse local analysis outputs and the match-disjoint training corpus."""
from datetime import datetime
import json
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices, QPixmap
from PySide6.QtWidgets import (QComboBox, QScrollArea, QCheckBox, QSpinBox, QMessageBox,
                               QWidget, QVBoxLayout, QHBoxLayout)
from .jobs import ROOT, RESULTS, history
from .widgets import label, line, button, box, Screen


def reveal(path):
    if not path.exists() or not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
        QMessageBox.warning(None, "无法打开", f"请检查文件是否存在及默认打开程序。\n{path}")


class History(QScrollArea):
    def __init__(self):
        super().__init__()
        self.setWidgetResizable(True)

    def refresh(self):
        pane, layout = box("", padding=0)
        layout.addWidget(line(label("成片库", "title"), None,
                              button("打开输出目录", lambda: reveal(RESULTS))))
        count = 0
        for folder, (title, media, output, detail) in history():
            when = datetime.fromtimestamp(folder.stat().st_mtime).strftime("%Y.%m.%d   %H:%M:%S")
            card, h = box("row", True, 16, 25)
            h.addWidget(label(title, "h2"))
            h.addWidget(label(detail, "muted"))
            h.addStretch()
            h.addWidget(label(when, "time"))
            if media:
                h.addWidget(button("播放", lambda m=media: reveal(m)))
            if output.suffix == ".html":
                h.addWidget(button("复盘", lambda p=output: reveal(p)))
            h.addWidget(button("文件夹", lambda f=folder: reveal(f)))
            count += 1
            layout.addWidget(card)
        if not count:
            layout.addWidget(label("还没有成片。回到工作台，选择素材后开始分析。", "muted"))
        layout.addStretch()
        self.setWidget(pane)


class Dataset(QWidget):
    path = ROOT / "datasets/ebard-v1"

    def __init__(self, open_event):
        super().__init__()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0,0,0,0)
        outer.setSpacing(14)
        outer.addWidget(line(label("篮球数据集", "title"), None,
                             button("打开数据目录", lambda: reveal(self.path))))
        try:
            meta = json.loads((self.path/"summary.json").read_text(encoding="utf8"))
            self.rows = json.loads((self.path/"frames.json").read_text(encoding="utf8"))
        except (OSError,ValueError):
            outer.addWidget(label("未找到完整数据集。请查看 docs/DATA.md。"))
            outer.addStretch()
            return
        split_names = {"train":"训练集", "val":"验证集", "test":"测试集"}
        self.split = QComboBox()
        for key, name in split_names.items():
            self.split.addItem(f"{name}    {meta['frames'][key]:,} 帧", key)
        main = QHBoxLayout()
        main.setSpacing(16)
        outer.addLayout(main, 1)
        left, l = box()
        self.screen = Screen()
        self.caption = label("", "time")
        self.caption.setMinimumWidth(90)
        self.caption.setSizePolicy(self.screen.sizePolicy().horizontalPolicy(), self.caption.sizePolicy().verticalPolicy())
        self.visible = QCheckBox("显示标注框")
        self.visible.setChecked(True)
        l.addWidget(line(self.split, None, self.visible))
        l.addWidget(self.screen, 1)
        self.index = QSpinBox()
        self.index.setMinimum(1)
        self.index.setPrefix("第 ")
        self.index.setSuffix(" 帧")
        l.addWidget(line(self.caption, None,
                         button("上一帧", self.index.stepDown), self.index,
                         button("下一帧", self.index.stepUp)))
        main.addWidget(left, 1)
        right, r = box(gap=10)
        right.setFixedWidth(330)
        r.addWidget(label("E-BARD   /   比赛检测", "h2"))
        r.addWidget(label(f"{len(meta['games'])} 场比赛    {meta['images']:,} 帧    {meta['boxes']:,} 个框", "muted"))
        r.addWidget(label("按比赛编号划分，同场帧只进入一个集合。", "muted"))
        r.addSpacing(5)
        self.stats = []
        for i, name in enumerate(["篮球", "篮筐", "球员", "裁判"]):
            k = label("●  " + name)
            k.setStyleSheet(f"color:{Screen.colors[i]}")
            stat = label("", "time")
            r.addWidget(line(k, None, stat))
            self.stats.append(stat)
        self.info = label("", "muted")
        r.addWidget(self.info)
        r.addStretch()
        r.addWidget(label("录像事件抽查", "h2"))
        self.events = QComboBox()
        for item in json.loads((ROOT/"assets/events.json").read_text(encoding="utf8")):
            if (ROOT/"datasets/footage"/item["file"]).is_file():
                self.events.addItem(item["title"], item)
        if self.events.count():
            r.addWidget(self.events)
            r.addWidget(button("在工作台定位事件", lambda: open_event(self.events.currentData())))
            r.addWidget(label("独立短片 · AI 目视初标，仍需人工复核", "muted"))
        main.addWidget(right)
        self.meta = meta
        self.split.currentIndexChanged.connect(self.reset_split)
        self.visible.toggled.connect(self.refresh)
        self.index.valueChanged.connect(self.refresh)
        self.reset_split()

    def reset_split(self):
        self.group = self.split.currentData()
        self.samples = [r for r in self.rows if r["split"] == self.group]
        self.index.setMaximum(len(self.samples))
        self.index.setValue(1)
        self.refresh()

    def refresh(self):
        if not hasattr(self, "samples"):
            return
        row = self.samples[self.index.value()-1]
        key = row["name"]
        image = QPixmap(str(self.path/"images"/self.group/(key+".jpg")))
        path = self.path/"labels"/self.group/(key+".txt")
        if image.isNull() or not path.is_file():
            self.screen.set(QPixmap())
            self.caption.setText("缺少图片或标签")
            return
        boxes = [tuple(map(float, s.split())) for s in path.read_text().splitlines()]
        self.screen.set(image, boxes if self.visible.isChecked() else [])
        self.caption.setText(key)
        self.caption.setToolTip(key)
        for i, field in enumerate(self.stats):
            total = self.meta["counts"][self.group][self.meta["classes"][i]]
            field.setText(f"{sum(b[0]==i for b in boxes)}  /  {total:,}")
        self.info.setText("当前帧 / 所选集合标注数")
