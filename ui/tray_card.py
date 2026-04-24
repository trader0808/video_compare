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
        self.setFixedSize(172, 122)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(2)

        self.thumb = QLabel()
        self.thumb.setFixedSize(160, 90)
        self.thumb.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.thumb.setText("Loading…")
        self.thumb.setStyleSheet(
            "background:#111; border-radius:4px; color:#666; font-size:11px;"
        )
        layout.addWidget(self.thumb)

        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)

        name = os.path.basename(self.path)
        short = name if len(name) <= 18 else name[:15] + "…"
        lbl = QLabel(short)
        lbl.setToolTip(self.path)
        lbl.setStyleSheet("color:#ccc; font-size:11px;")

        btn = QPushButton("✕")
        btn.setFixedSize(18, 18)
        btn.setStyleSheet(
            "QPushButton{color:#888;background:none;border:none;font-size:10px;}"
            "QPushButton:hover{color:#f55;}"
        )
        btn.clicked.connect(lambda: self.remove_requested.emit(self.path))

        row.addWidget(lbl)
        row.addStretch()
        row.addWidget(btn)
        layout.addLayout(row)

        self.setStyleSheet(
            "TrayCard{background:#333;border-radius:6px;border:2px solid #444;}"
            "TrayCard:hover{border-color:#5a9fd4;}"
        )

    def set_thumbnail(self, pixmap: QPixmap):
        self.thumb.setText("")
        self.thumb.setPixmap(
            pixmap.scaled(
                160, 90,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )

    # ── drag support ──────────────────────────────────────────────────────────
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
