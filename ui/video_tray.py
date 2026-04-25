import os

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import QWidget, QHBoxLayout, QLabel, QVBoxLayout

from core.thumbnail_worker import ThumbnailWorker
from ui.tray_card import TrayCard


class VideoTray(QWidget):
    video_added   = Signal(str)
    video_removed = Signal(str)
    limit_reached = Signal()      # emitted when user tries to add a 5th video

    MAX_VIDEOS = 4

    def __init__(self, parent=None):
        super().__init__(parent)
        self._cards: dict[str, TrayCard] = {}
        self._workers: list[ThumbnailWorker] = []
        self.setAcceptDrops(True)
        self.setFixedHeight(152)
        self._setup_ui()

    def _setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── header bar ────────────────────────────────────────────────────────
        header = QWidget()
        header.setFixedHeight(22)
        header.setStyleSheet("background:#202020;")
        hdr_row = QHBoxLayout(header)
        hdr_row.setContentsMargins(12, 0, 12, 0)

        title_lbl = QLabel("VIDEO LIBRARY")
        title_lbl.setStyleSheet(
            "color:#555; font-size:10px; font-weight:bold; letter-spacing:1px;"
        )

        self._slot_lbl = QLabel("0 / 4")
        self._slot_lbl.setStyleSheet("color:#555; font-size:10px;")

        hdr_row.addWidget(title_lbl)
        hdr_row.addStretch()
        hdr_row.addWidget(self._slot_lbl)
        root.addWidget(header)

        # ── cards area ────────────────────────────────────────────────────────
        self._cards_widget = QWidget()
        self._cards_widget.setStyleSheet("background:#1a1a1a;")
        self._layout = QHBoxLayout(self._cards_widget)
        self._layout.setContentsMargins(10, 6, 10, 6)
        self._layout.setSpacing(8)

        self._hint = QLabel("Drop video files here")
        self._hint.setStyleSheet("color:#444; font-size:13px;")
        self._hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._layout.addWidget(self._hint)
        self._layout.addStretch()

        root.addWidget(self._cards_widget, 1)

        self.setStyleSheet("VideoTray{border-top:1px solid #2d2d2d;}")

    # ── public API ────────────────────────────────────────────────────────────
    def add_video(self, path: str) -> bool:
        if path in self._cards:
            return False
        if len(self._cards) >= self.MAX_VIDEOS:
            self.limit_reached.emit()
            return False

        card = TrayCard(path)
        card.remove_requested.connect(self.remove_video)
        self._cards[path] = card
        self._layout.insertWidget(self._layout.count() - 1, card)
        self._refresh()

        worker = ThumbnailWorker(path)
        worker.thumbnail_ready.connect(self._on_thumb_ready)
        self._workers.append(worker)
        worker.start()

        self.video_added.emit(path)
        return True

    def remove_video(self, path: str):
        if path in self._cards:
            card = self._cards.pop(path)
            self._layout.removeWidget(card)
            card.deleteLater()
            self._refresh()
            self.video_removed.emit(path)

    def has_video(self, path: str) -> bool:
        return path in self._cards

    # ── internals ─────────────────────────────────────────────────────────────
    def _refresh(self):
        n = len(self._cards)
        self._hint.setVisible(n == 0)
        self._slot_lbl.setText(f"{n} / {self.MAX_VIDEOS}")
        color = "#c0392b" if n >= self.MAX_VIDEOS else "#555"
        self._slot_lbl.setStyleSheet(f"color:{color}; font-size:10px;")

    def _on_thumb_ready(self, path: str, pixmap):
        if path in self._cards:
            self._cards[path].set_thumbnail(pixmap)

    # ── drag & drop ───────────────────────────────────────────────────────────
    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent):
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            if os.path.isfile(path):
                self.add_video(path)
        event.acceptProposedAction()
