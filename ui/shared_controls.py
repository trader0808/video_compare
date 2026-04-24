from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QSlider, QLabel,
)

_SLIDER_STYLE = """
    QSlider::groove:horizontal {
        background: #444; height: 4px; border-radius: 2px;
    }
    QSlider::handle:horizontal {
        background: #4a90d9; width: 12px; height: 12px;
        margin: -4px 0; border-radius: 6px;
    }
    QSlider::sub-page:horizontal {
        background: #4a90d9; border-radius: 2px;
    }
"""

_BTN_STYLE = """
    QPushButton {
        background: #4a90d9; color: white; border: none;
        border-radius: 4px; padding: 0 20px; font-size: 13px;
    }
    QPushButton:hover { background: #5aa0e9; }
    QPushButton:pressed { background: #3a80c9; }
"""


class SharedControls(QWidget):
    play_pause_clicked = Signal()
    seek_requested     = Signal(int)   # ms

    def __init__(self, parent=None):
        super().__init__(parent)
        self._duration    = 1
        self._user_seeking = False
        self._setup_ui()

    def _setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(14, 6, 14, 8)
        root.setSpacing(6)

        # ── timeline row ──────────────────────────────────────────────────────
        tl = QHBoxLayout()

        self._pos_lbl = QLabel("0:00")
        self._pos_lbl.setStyleSheet("color:#aaa; font-size:11px;")
        self._pos_lbl.setFixedWidth(40)

        self._timeline = QSlider(Qt.Orientation.Horizontal)
        self._timeline.setRange(0, 10000)
        self._timeline.sliderPressed.connect(lambda: setattr(self, "_user_seeking", True))
        self._timeline.sliderMoved.connect(self._on_seek_move)
        self._timeline.sliderReleased.connect(self._on_seek_release)
        self._timeline.setStyleSheet(_SLIDER_STYLE)

        self._dur_lbl = QLabel("0:00")
        self._dur_lbl.setStyleSheet("color:#aaa; font-size:11px;")
        self._dur_lbl.setFixedWidth(40)
        self._dur_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        tl.addWidget(self._pos_lbl)
        tl.addWidget(self._timeline, 1)
        tl.addWidget(self._dur_lbl)
        root.addLayout(tl)

        # ── controls row ──────────────────────────────────────────────────────
        ctrl = QHBoxLayout()

        self._play_btn = QPushButton("▶   Play All")
        self._play_btn.setFixedHeight(32)
        self._play_btn.setStyleSheet(_BTN_STYLE)
        self._play_btn.clicked.connect(self.play_pause_clicked)

        hint = QLabel("Ctrl + Scroll to zoom")
        hint.setStyleSheet("color:#555; font-size:11px;")

        ctrl.addWidget(self._play_btn)
        ctrl.addStretch()
        ctrl.addWidget(hint)
        root.addLayout(ctrl)

        self.setStyleSheet("SharedControls{background:#252525; border-top:1px solid #3a3a3a;}")

    # ── public API ────────────────────────────────────────────────────────────
    def set_playing(self, playing: bool):
        self._play_btn.setText("⏸   Pause All" if playing else "▶   Play All")

    def set_duration(self, ms: int):
        if ms > 0:
            self._duration = ms
            self._dur_lbl.setText(self._fmt(ms))

    def update_position(self, ms: int):
        if self._user_seeking:
            return
        self._pos_lbl.setText(self._fmt(ms))
        if self._duration > 0:
            self._timeline.setValue(int(ms * 10000 / self._duration))

    # ── internals ─────────────────────────────────────────────────────────────
    def _on_seek_move(self, value: int):
        ms = int(value * self._duration / 10000)
        self._pos_lbl.setText(self._fmt(ms))
        self.seek_requested.emit(ms)

    def _on_seek_release(self):
        self._user_seeking = False
        ms = int(self._timeline.value() * self._duration / 10000)
        self.seek_requested.emit(ms)

    @staticmethod
    def _fmt(ms: int) -> str:
        s = ms // 1000
        return f"{s // 60}:{s % 60:02d}"
