import os

from PySide6.QtCore import Qt, Signal, QMimeData
from PySide6.QtGui import QPixmap, QDrag
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton


class TrayCard(QWidget):
    remove_requested = Signal(str)

    def __init__(self, path: str, parent=None):
        super().__init__(parent)
        self.path = path
        self._drag_start = None
        self.setFixedSize(176, 126)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(4)

        self.thumb = QLabel()
        self.thumb.setFixedSize(162, 92)
        self.thumb.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.thumb.setText("Loading…")
        self.thumb.setStyleSheet(
            "background:#111; border-radius:6px; color:#555; font-size:11px;"
        )
        layout.addWidget(self.thumb)

        row = QHBoxLayout()
        row.setContentsMargins(2, 0, 2, 0)

        name = os.path.basename(self.path)
        short = name if len(name) <= 20 else name[:17] + "…"
        lbl = QLabel(short)
        lbl.setToolTip(self.path)
        lbl.setStyleSheet("color:#bbb; font-size:11px;")

        btn = QPushButton("✕")
        btn.setFixedSize(16, 16)
        btn.setStyleSheet(
            "QPushButton{color:#666;background:none;border:none;font-size:10px;}"
            "QPushButton:hover{color:#ff5555;}"
        )
        btn.clicked.connect(lambda: self.remove_requested.emit(self.path))

        row.addWidget(lbl)
        row.addStretch()
        row.addWidget(btn)
        layout.addLayout(row)

        self.setStyleSheet("""
            TrayCard {
                background: #2c2c2c;
                border-radius: 8px;
                border: 1.5px solid #404040;
            }
            TrayCard:hover {
                background: #323232;
                border-color: #4a90d9;
            }
        """)

    def set_thumbnail(self, pixmap: QPixmap):
        self.thumb.setText("")
        scaled = pixmap.scaled(
            162, 92,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.thumb.setPixmap(scaled)
        self.thumb.setStyleSheet("background:#111; border-radius:6px;")

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_start = event.position().toPoint()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._drag_start and (
            event.position().toPoint() - self._drag_start
        ).manhattanLength() > 10:
            drag = QDrag(self)
            mime = QMimeData()
            mime.setText(self.path)
            drag.setMimeData(mime)
            if self.thumb.pixmap() and not self.thumb.pixmap().isNull():
                drag.setPixmap(self.thumb.pixmap().scaled(80, 45))
            drag.exec(Qt.DropAction.CopyAction)
            self._drag_start = None
        super().mouseMoveEvent(event)
