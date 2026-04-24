from PySide6.QtCore import Signal
from PySide6.QtWidgets import QWidget, QHBoxLayout, QPushButton

_BTN_STYLE = """
    QPushButton {
        background: #4a90d9; color: white; border: none;
        border-radius: 4px; padding: 0 20px; font-size: 13px;
    }
    QPushButton:hover  { background: #5aa0e9; }
    QPushButton:pressed { background: #3a80c9; }
"""


class SharedControls(QWidget):
    play_pause_clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self):
        row = QHBoxLayout(self)
        row.setContentsMargins(14, 6, 14, 6)

        self._play_btn = QPushButton("▶   Play All")
        self._play_btn.setFixedHeight(32)
        self._play_btn.setStyleSheet(_BTN_STYLE)
        self._play_btn.clicked.connect(self.play_pause_clicked)

        row.addWidget(self._play_btn)
        row.addStretch()

        self.setStyleSheet(
            "SharedControls{background:#252525; border-top:1px solid #3a3a3a;}"
        )

    def set_playing(self, playing: bool):
        self._play_btn.setText("⏸   Pause All" if playing else "▶   Play All")
