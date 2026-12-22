"""VisionCourt local editing workstation."""
import json
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QSize
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (QApplication, QWidget, QMainWindow, QHBoxLayout, QVBoxLayout,
    QStackedWidget, QCheckBox, QComboBox, QLineEdit, QSpinBox, QProgressBar,
    QFileDialog, QMessageBox, QScrollArea)

from .pairs import choose_pair
from .jobs import ROOT, RESULTS, Job, MODES, export_error, result
from .widgets import button, label, box, line, Preview
from .library import Dataset, History, reveal


def tabs(names, select, style):
    items = []
    for i, name in enumerate(names):
        item = button(name, lambda k=i: select(k), style)
        item.setCheckable(True)
        items.append(item)
    return items


def mark(items, selected):
    for i, item in enumerate(items):
        item.setChecked(i == selected)


class Studio(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("逐帧 VisionCourt  ·  篮球影像工作台")
        icon = QIcon(str(ROOT / "assets/mark.svg"))
        self.setWindowIcon(icon)
        self.setAcceptDrops(True)
        screen = QApplication.primaryScreen().availableGeometry()
        self.resize(min(1250, screen.width()-42), min(805, screen.height()-62))
        self.setMinimumSize(min(970,screen.width()-30), min(610,screen.height()-60))
        self.process = None
        self.poll = QTimer(self)
        self.poll.setInterval(360)
        self.poll.timeout.connect(self.check)
        self.current = 0
        self.paths = [ROOT / "trial_inputs" / (k+".mp4") for k in "AB"]
        outer, v = box("", padding=0, gap=0)
        self.setCentralWidget(outer)
        head, h = box("header", True, 0, 10)
        h.setContentsMargins(28, 12, 28, 12)
        logo = label("")
        logo.setPixmap(icon.pixmap(QSize(38,38)))
        h.addWidget(logo)
        h.addWidget(label("逐帧", "name"))
        h.addWidget(label("VisionCourt", "caps"))
        h.addSpacing(32)
        self.nav = tabs(["剪辑工作台", "成片库", "数据集"], self.navigate, "nav")
        for b in self.nav:
            h.addWidget(b)
        h.addStretch()
        h.addWidget(label("●   本地处理", "live"))
        v.addWidget(head)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self.pages = QStackedWidget()
        self.pages.setContentsMargins(24,15,24,14)
        scroll.setWidget(self.pages)
        v.addWidget(scroll,1)
        self.build_editor()
        self.library = History()
        self.pages.addWidget(self.library)
        self.pages.addWidget(Dataset(self.open_event))
        self.navigate(0)
        self.switch_mode(0)
        if not all(p.is_file() for p in self.paths):
            self.reset_button.hide()
            self.state.setText("请拖入同场两路录像，或点击双机素材。研究样例可用目录内的脚本获取。")

    def build_editor(self):
        editor, layout = box("", padding=0, gap=10)
        self.pages.addWidget(editor)
        self.heading = label("双机位自动剪辑", "title")
        self.badge = label("示例素材", "orange")
        self.reset_button = button("恢复示例", self.reset_inputs, "flat")
        layout.addWidget(line(self.heading, self.badge, None,
                              button("双机素材", lambda: choose_pair(self)), self.reset_button,
                              button("查看示例复盘  ↗" if (ROOT / "trial_inputs/A.mp4").exists() else "查看成片库", self.demo)))
        columns = QHBoxLayout()
        columns.setSpacing(16)
        layout.addLayout(columns,1)
        panel, left = box()
        columns.addWidget(panel,1)
        self.cams = tabs(["机位 A", "机位 B"], self.switch_camera, "tab")
        left.addWidget(line(*self.cams, None, label("静音预览", "muted"),
                            button("打开原片  ↗", lambda: reveal(self.paths[self.current]), "flat")))
        self.preview = Preview()
        left.addWidget(self.preview, 1)
        right, r = box(gap=9, padding=16)
        self.settings = right
        right.setFixedWidth(366)
        columns.addWidget(right)
        self.mode_tabs = tabs(MODES, self.switch_mode, "tab")
        r.addWidget(line(*self.mode_tabs))
        self.input_rows, self.file_labels = [], []
        for i,k in enumerate("AB"):
            name = label("", "time")
            row = line(label("机位 "+k, "muted"), name, None,
                       button("选择视频", lambda n=i: self.choose(n)))
            r.addWidget(row)
            self.input_rows.append(row)
            self.file_labels.append(name)
        divider, _ = box("line", padding=0)
        divider.setFixedHeight(1)
        r.addWidget(divider)
        self.seconds = QSpinBox()
        self.seconds.setRange(1,120)
        self.seconds.setValue(10)
        self.seconds.setSuffix(" 秒")
        self.seconds.setFixedWidth(160)
        r.addWidget(line(label("分析时长"), None, self.seconds))
        self.offset = QLineEdit()
        self.offset.setFixedWidth(160)
        self.offset.setPlaceholderText("自动同步")
        self.offset.setToolTip("同一动作在 B 中的时间减去在 A 中的时间，可为负数。")
        self.sync = line(label("机位时差（秒）"), None, self.offset)
        r.addWidget(self.sync)
        self.special = QCheckBox("篮球专项追踪")
        self.special.setChecked(True)
        r.addWidget(self.special)
        self.device = QComboBox()
        self.device.addItem("自动选择", "")
        self.device.addItem("显卡 1 · 自动校验", "1")
        self.device.addItem("CPU", "cpu")
        self.device.setFixedWidth(160)
        cfg = ROOT / "studio.local.json"
        if cfg.is_file():
            try:
                device = json.loads(cfg.read_text(encoding="utf-8-sig")).get("device")
                self.device.setCurrentIndex(max(0, self.device.findData(device)))
            except (OSError, ValueError, AttributeError):
                pass
        self.device_row = line(label("推理设备"), None, self.device)
        r.addWidget(self.device_row)
        self.tip = label("", "muted")
        self.tip.setWordWrap(True)
        self.tip.setMinimumHeight(44)
        r.addWidget(self.tip)
        r.addStretch()
        self.launch = button("开始剪辑", self.start, "action")
        r.addWidget(self.launch)
        foot, info = box("row", True, 9)
        self.state = label("就绪   ·   可直接试用，或将视频拖进窗口", "muted")
        self.state.setWordWrap(True)
        info.addWidget(self.state,1)
        self.busy = QProgressBar()
        self.busy.setFixedSize(122,5)
        self.busy.setRange(0,0)
        self.busy.hide()
        info.addWidget(self.busy)
        self.open_result = button("打开结果  ↗", lambda: reveal(self.last))
        self.open_result.hide()
        info.addWidget(self.open_result)
        self.files = button("输出目录", lambda: reveal(getattr(self, "dest", RESULTS)), "flat")
        info.addWidget(self.files)
        layout.addWidget(foot)

    def navigate(self, page):
        if page:
            self.preview.stop()
        if page == 1:
            self.library.refresh()
        mark(self.nav, page)
        self.pages.setCurrentIndex(page)

    def switch_mode(self, mode):
        if mode == 2 and self.paths[0] == ROOT/"trial_inputs/A.mp4" and (ROOT/"media/video3.mp4").exists():
            self.paths[0] = ROOT/"media/video3.mp4"
        elif mode != 2 and self.paths[0] == ROOT/"media/video3.mp4" and self.paths[1] == ROOT/"trial_inputs/B.mp4":
            self.paths[0] = ROOT/"trial_inputs/A.mp4"
        self.mode = mode
        mark(self.mode_tabs, mode)
        self.heading.setText(["双机位自动剪辑", "单机画面防抖", "投篮候选提取"][mode])
        for w in (self.input_rows[1], self.sync, self.special, self.cams[1]):
            w.setVisible(mode == 0)
        self.device_row.setVisible(mode != 1)
        self.tip.setText([
            "选同场两路录像，音轨取自 A。时差留空可自动同步，手动时填 B 时间减 A 时间。",
            "仅处理机位 A。自动修正镜头抖动，并导出防抖视频和左右对比画面。",
            "仅处理机位 A。根据球迹和篮筐位置导出疑似投篮片段，命中与否需人工确认。"
        ][mode])
        self.launch.setText(["开始自动剪辑", "生成防抖对比", "提取投篮候选"][mode])
        self.switch_camera(0)

    def switch_camera(self, i):
        self.current = i
        mark(self.cams, i)
        for field, path in zip(self.file_labels, self.paths):
            field.setText(field.fontMetrics().elidedText(path.name, Qt.ElideMiddle, 139) if path.is_file() else "待选择")
            field.setToolTip(str(path))
        self.preview.load(self.paths[i])
        paths = self.paths[:1 if self.mode else 2]
        self.badge.setText("示例素材" if all(p.is_file() and p.parent in (ROOT/"trial_inputs", ROOT/"media") for p in paths) else "")

        if (not self.mode and self.paths[0].parent == self.paths[1].parent
                and {p.name for p in self.paths} == {"A.mp4", "B.mp4"}
                and self.paths[0].is_relative_to(ROOT/"datasets/court-pairs")):
            self.badge.setText(self.paths[0].parent.name)
            if not self.offset.text():
                self.offset.setText("0")
            self.tip.setText("同一时段的两路独立录像，已按采集时间或帧号同步。素材无声，时差使用 0 秒。")
        elif not self.mode:
            self.tip.setText("选同场两路录像，音轨取自 A。时差留空可自动同步，手动时填 B 时间减 A 时间。")

    def choose(self, index):
        name, _ = QFileDialog.getOpenFileName(self, "选择机位录像", str(self.paths[index].parent),
                                               "视频 (*.mp4 *.mov *.mkv *.avi *.m4v *.webm *.mts);;所有文件 (*)")
        if name:
            self.paths[index] = Path(name)
            self.offset.clear()
            self.switch_camera(index)

    def dragEnterEvent(self, event):
        if not self.process and event.mimeData().hasUrls() and all(
                u.isLocalFile() and Path(u.toLocalFile()).suffix.lower() in
                (".mp4",".avi",".mkv",".mov",".m4v",".webm",".mts") for u in event.mimeData().urls()):
            event.acceptProposedAction()

    def dropEvent(self, event):
        files = [Path(u.toLocalFile()) for u in event.mimeData().urls()]
        self.navigate(0)
        self.offset.clear()
        if len(files) == 1:
            self.paths[self.current] = files[0]
            self.switch_camera(self.current)
        elif len(files) == 2:
            self.paths = files
            self.switch_mode(0)
        else:
            QMessageBox.information(self, "选择视频", "一次最多拖入两段视频。")
        event.acceptProposedAction()

    def reset_inputs(self):
        self.offset.clear()
        self.seconds.setValue(10)
        self.paths = [ROOT/"trial_inputs"/(k+".mp4") for k in "AB"]
        if self.mode == 2:
            self.paths[0] = ROOT/"media/video3.mp4"
        self.switch_camera(0)

    def open_event(self, item):
        if self.process:
            QMessageBox.information(self, "正在处理", "导出完成后可以切换录像。")
            return
        self.navigate(0)
        self.paths[0] = ROOT/"datasets/footage"/item["file"]
        self.offset.clear()
        self.switch_mode(2)
        self.preview.seek(item["frame"])
        self.badge.setText(item["title"])

    def demo(self):
        if not (ROOT / "trial_inputs/A.mp4").exists():
            self.navigate(1)
            return
        for key in ["v2/trial", "trial"]:
            path = RESULTS / key / "index.html"
            if path.is_file():
                reveal(path)
                return
        QMessageBox.information(self, "暂无复盘", "选择双机剪辑，恢复示例，然后开始自动剪辑。")

    def start(self):
        if self.process:
            return
        self.preview.stop()
        self.job = Job(self.mode, *self.paths, self.seconds.value(), self.offset.text(), self.special.isChecked())
        try:
            self.process, self.dest = self.job.start(self.device.currentData())
        except (ValueError, OSError) as exc:
            QMessageBox.warning(self,"无法启动",str(exc))
            return
        self.state.setText("正在读取素材并分析画面…")
        self.busy.show()
        self.open_result.hide()
        self.launch.setEnabled(False)
        self.settings.setEnabled(False)
        self.reset_button.setEnabled(False)
        self.poll.start()

    def check(self):
        code = self.process.poll()
        try:
            info = (self.dest/"run.log").read_text(encoding="utf8",errors="replace")
        except OSError:
            info = ""
        if code is None:
            if "Analyzed B" in info:
                self.state.setText("已完成双机分析，正在合成视频…")
            elif "Analyzed A" in info:
                self.state.setText("机位 A 已完成，正在分析机位 B…")
            return
        self.poll.stop()
        self.busy.hide()
        self.process = None
        self.settings.setEnabled(True)
        self.reset_button.setEnabled(True)
        self.launch.setEnabled(True)
        try:
            item = result(self.dest) if not code else None
        except (OSError, ValueError, TypeError, KeyError):
            item = None
        if not item:
            self.state.setText("未完成 · 打开输出目录可查看 run.log")
            QMessageBox.warning(self,"导出失败",export_error(info))
            return
        title, media, self.last, detail = item
        self.state.setText(f"{title}完成    /    {detail}")
        self.open_result.setText("查看复盘  ↗" if self.job.mode == 0 else "打开结果  ↗")
        self.open_result.show()
        if self.pages.currentIndex() == 1:
            self.library.refresh()

    def closeEvent(self, event):
        if self.process:
            QMessageBox.information(self,"正在处理","正在写入本地文件，请等待导出完成后再关闭。")
            event.ignore()
            return
        self.preview.close_video()
        event.accept()


def run():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(Path(__file__).with_name("style.qss").read_text(encoding="utf8"))
    w = Studio()
    w.show()
    return app.exec()
