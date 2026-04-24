import cv2
from PySide6.QtCore import QThread, Signal
from PySide6.QtGui import QImage, QPixmap


class ThumbnailWorker(QThread):
    thumbnail_ready = Signal(str, QPixmap)  # path, pixmap

    THUMB_W = 160
    THUMB_H = 90

    def __init__(self, path: str):
        super().__init__()
        self.path = path

    def run(self):
        try:
            cap = cv2.VideoCapture(self.path)
            total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, int(total * 0.1)))
            ret, frame = cap.read()
            cap.release()

            if not ret:
                return

            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            h, w = frame.shape[:2]
            scale = min(self.THUMB_W / w, self.THUMB_H / h)
            nw, nh = int(w * scale), int(h * scale)
            frame = cv2.resize(frame, (nw, nh))

            img = QImage(frame.data, nw, nh, nw * 3, QImage.Format.Format_RGB888)
            self.thumbnail_ready.emit(self.path, QPixmap.fromImage(img))
        except Exception as e:
            print(f"[thumbnail] {self.path}: {e}")
