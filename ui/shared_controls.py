from PySide6.QtCore import Signal
from PySide6.QtWidgets import QWidget, QHBoxLayout, QPushButton, QLabel

_BTN_STYLE = """
    QPushButton {
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
            stop:0 #5aa0e9, stop:1 #3a7bc8);
        color: white;
        border: none;
        border-radius: 6px;
        padding: 0 28px;
        font-size: 13px;
        font-weight: bold;
        min-height: 36px;
    }
    QPushButton:hover {
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
            stop:0 #6ab0f9, stop:1 #4a8bd8);
    }
    QPushButton:pressed {
        background: #2a6ab8;
    }
"""


class SharedControls(QWidget):
    play_pause_clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self):
        row = QHBoxLayout(self)
        row.setContentsMargins(14, 8, 14, 8)
        row.setSpacing(12)

        self._play_btn = QPushButton("▶   Play All")
        self._play_btn.setStyleSheet(_BTN_STYLE)
        self._play_btn.clicked.connect(self.play_pause_clicked)

        hint = QLabel("Space · Ctrl+Scroll zoom · Ctrl+Drag pan")
        hint.setStyleSheet("color:#3a3a3a; font-size:10px;")

        row.addWidget(self._play_btn)
        row.addStretch()
        row.addWidget(hint)

        self.setStyleSheet(
            "SharedControls{"
            "background:#1e1e1e;"
            "border-top:1px solid #2d2d2d;"
            "border-bottom:1px solid #2d2d2d;"
            "}"
        )
        self.setFixedHeight(52)

    def set_playing(self, playing: bool):
        self._play_btn.setText("⏸   Pause All" if playing else "▶   Play All")
