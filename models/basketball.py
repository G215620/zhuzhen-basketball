"""CPU/DirectML adapter for ortizeg/basketball-yolox-s-800. See SOURCES.md."""
from pathlib import Path

import cv2 as cv
import numpy as np

from inference import Engine

MODEL = Path(__file__).with_name("yolox_s_basketball_800.onnx")
DIGEST = "dc5a5afe11ac75ba9c80f1975cb1f7dc8bc738a6a37a8a4ecfb78fa196b3b425"
URL = ("https://huggingface.co/ortizeg/basketball-yolox-s-800/resolve/"
       "0f420424e1f7574a471d8d7ff0ef20c83f2c1f24/" + MODEL.name)
# Map raw10 to this project's IDs; omit jersey numbers and referees.
# Ball-in-basket is a ball candidate, never an automatic scoring decision.
GROUPS = ((0, (3, 4, 5, 6, 7), .37), (32, (0, 1), .20), (33, (9,), .30))


class BasketballDetector:
    def __init__(self, backend=None):
        self.net = Engine(MODEL, DIGEST, backend)

    def __call__(self, frame):
        height, width = frame.shape[:2]
        scale = 800 / max(height, width)
        h, w = round(height * scale), round(width * scale)
        # This checkpoint expects unscaled BGR pixels, top-left aligned.
        image = np.full((800, 800, 3), 114, np.uint8)
        image[:h, :w] = cv.resize(frame, (w, h))
        raw = self.net(cv.dnn.blobFromImage(image))[0]
        return self.decode(raw, width, height, scale)

    @staticmethod
    def decode(raw, width, height, scale):
        if raw.shape != (13125, 15):
            raise ValueError(f"Unexpected basketball model output: {raw.shape}")
        # The export already decodes grids and applies sigmoid.
        z = raw[raw[:, 4] >= .20]
        z = z[np.isfinite(z).all(axis=1)]
        if not len(z):
            return []
        centers, sizes = z[:, :2] / scale, z[:, 2:4] / scale
        lo = np.clip(centers - sizes / 2, 0, [width, height]).round().astype(int)
        hi = np.clip(centers + sizes / 2, 0, [width, height]).round().astype(int)
        boxes = np.column_stack((lo, hi - lo))
        scores = z[:, 4:5] * z[:, 5:]
        classes = scores.argmax(axis=1)
        conf = scores.max(axis=1)
        result = []
        for label, group, threshold in GROUPS:
            mask = np.isin(classes, group) & (conf > threshold)
            mask &= (boxes[:, 2] >= 2) & (boxes[:, 3] >= (30 if label == 0 else 2))
            if not mask.any():
                continue
            rects = boxes[mask].tolist()
            values = conf[mask].tolist()
            for j in np.ravel(cv.dnn.NMSBoxes(rects, values, threshold, .5)):
                result.append((label, *rects[j], round(values[j], 3)))
        return result
