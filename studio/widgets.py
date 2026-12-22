"""Shared Qt controls and local, silent frame preview."""
from pathlib import Path
import cv2
from PySide6.QtCore import Qt, QTimer, QSize, QRectF
from PySide6.QtGui import QColor, QPainter, QImage, QPixmap, QPainterPath, QPen
from PySide6.QtWidgets import (QWidget, QLabel, QFrame, QVBoxLayout, QHBoxLayout,
                               QPushButton, QSlider, QSizePolicy)


def label(text, style=""):
    item = QLabel(text)
    item.setTextFormat(Qt.PlainText)
    item.setObjectName(style)
    return item


def button(text, callback, style=""):
    item = QPushButton(text)
    item.setObjectName(style)
    item.setCursor(Qt.PointingHandCursor)
    item.clicked.connect(lambda: callback())
    return item


def box(style="box", horizontal=False, padding=18, gap=12):
    w = QFrame()
    w.setObjectName(style)
    layout = (QHBoxLayout if horizontal else QVBoxLayout)(w)
    layout.setContentsMargins(padding, padding, padding, padding)
    layout.setSpacing(gap)
    return w, layout


def line(*items, gap=9):
    w, layout = box("", True, 0, gap)
    for item in items:
        if item is None:
            layout.addStretch()
        else:
            layout.addWidget(item)
    return w


def pixmap(frame):
    h, w = frame.shape[:2]
    return QPixmap.fromImage(QImage(frame.data, w, h, frame.strides[0], QImage.Format_BGR888).copy())


def stamp(seconds):
    t = int(seconds * 10)
    return f"{t//600:02d}:{t//10%60:02d}.{t%10}"


class Screen(QWidget):
    colors = ["#ff7c3e", "#57d5fa", "#70e9ab", "#e29aff"]

    def __init__(self):
        super().__init__()
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMinimumSize(270, 185)
        self.image = QPixmap()
        self.boxes = []

    def set(self, image, boxes=()):
        self.image, self.boxes = image, boxes
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        clip = QPainterPath()
        clip.addRoundedRect(QRectF(self.rect()), 10, 10)
        p.setClipPath(clip)
        p.fillRect(self.rect(), QColor("#07090c"))
        if self.image.isNull():
            p.setPen(QColor("#b4becc"))
            p.drawText(self.rect(), Qt.AlignCenter, "请选择本地视频或拖入文件")
        else:
            size = self.image.size().scaled(self.size(), Qt.KeepAspectRatio)
            w, h = size.width(), size.height()
            x, y = (self.width()-w)//2, (self.height()-h)//2
            p.drawPixmap(x, y, w, h, self.image)
            for c, cx, cy, bw, bh in self.boxes:
                p.setPen(QPen(QColor(self.colors[int(c)]), 2))
                p.drawRect(QRectF(x+(cx-bw/2)*w, y+(cy-bh/2)*h, bw*w, bh*h))
        p.end()


class Preview(QWidget):
    def __init__(self):
        super().__init__()
        self.cap = None
        self.rate = 25
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.next_frame)
        self.video = Screen()
        self.slider = QSlider(Qt.Horizontal)
        self.slider.sliderPressed.connect(self.stop)
        self.slider.actionTriggered.connect(lambda _: self.seek(self.slider.sliderPosition()))
        self.play = button("▶", self.toggle)
        self.play.setFixedSize(42, 32)
        self.play.setAccessibleName("播放或暂停")
        self.clock = label("00:00.0", "time")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        layout.addWidget(self.video, 1)
        layout.addWidget(line(self.play, self.slider, self.clock))

    def load(self, path):
        self.close_video()
        self.video.set(QPixmap())
        self.play.setEnabled(False)
        self.slider.setEnabled(False)
        self.clock.setText("—")
        if not Path(path).is_file():
            return
        self.cap = cv2.VideoCapture(str(path))
        if not self.cap.isOpened():
            self.close_video()
            return
        self.rate = self.cap.get(cv2.CAP_PROP_FPS) or 25
        self.total = max(1, int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT)))
        self.slider.setRange(0, self.total-1)
        self.play.setEnabled(True)
        self.slider.setEnabled(True)
        self.next_frame()

    def stop(self):
        self.timer.stop()
        self.play.setText("▶")

    def close_video(self):
        self.stop()
        if self.cap is not None:
            self.cap.release()
            self.cap = None

    def toggle(self):
        if self.timer.isActive():
            self.stop()
        elif self.cap is not None:
            if self.slider.value() >= self.total-1:
                self.seek(0)
            self.timer.start(max(5, round(1000/self.rate)))
            self.play.setText("Ⅱ")

    def seek(self, i):
        if self.cap is not None:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, i)
            self.next_frame()

    def next_frame(self):
        ok, frame = self.cap.read()
        if not ok:
            self.stop()
            return
        i = max(0, int(self.cap.get(cv2.CAP_PROP_POS_FRAMES))-1)
        if frame.shape[1] > 1440:
            frame = cv2.resize(frame, (1440,round(1440*frame.shape[0]/frame.shape[1])))
        self.video.set(pixmap(frame))
        self.slider.setValue(i)
        self.clock.setText(stamp(i/self.rate)+" / "+stamp(self.total/self.rate))
