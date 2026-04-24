import os

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import QWidget, QHBoxLayout, QLabel

from core.thumbnail_worker import ThumbnailWorker
from ui.tray_card import TrayCard


class VideoTray(QWidget):
    video_added = Signal(str)
    video_removed = Signal(str)

    MAX_VIDEOS = 4

    def __init__(self, parent=None):
        super().__init__(parent)
        self._cards: dict[str, TrayCard] = {}
        self._workers: list[ThumbnailWorker] = []
        self.setAcceptDrops(True)
        self.setFixedHeight(144)
        self._setup_ui()

    def _setup_ui(self):
        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(10, 8, 10, 8)
        self._layout.setSpacing(8)

        self._hint = QLabel("Drop video files here  (up to 4 videos)")
        self._hint.setStyleSheet("color:#555; font-size:13px;")
        self._hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._layout.addWidget(self._hint)
        self._layout.addStretch()

        self.setStyleSheet("background:#1c1c1c; border-top:1px solid #3a3a3a;")

    # ── public API ────────────────────────────────────────────────────────────
    def add_video(self, path: str) -> bool:
        if path in self._cards or len(self._cards) >= self.MAX_VIDEOS:
            return False

        card = TrayCard(path)
        card.remove_requested.connect(self.remove_video)
        self._cards[path] = card
        # Insert before the trailing stretch
        self._layout.insertWidget(self._layout.count() - 1, card)
        self._refresh_hint()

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
            self._refresh_hint()
            self.video_removed.emit(path)

    def has_video(self, path: str) -> bool:
        return path in self._cards

    # ── internals ─────────────────────────────────────────────────────────────
    def _refresh_hint(self):
        self._hint.setVisible(len(self._cards) == 0)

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
