import os

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QDragEnterEvent, QDropEvent, QColor, QPainter
from PySide6.QtWidgets import QHBoxLayout, QLabel, QMainWindow, QVBoxLayout, QWidget

from core.sync_controller import SyncController
from core.video_manager import VideoManager
from ui.shared_controls import SharedControls
from ui.video_panel import VideoPanel
from ui.video_tray import VideoTray


class _Toast(QWidget):
    """Floating notification that fades in at the bottom of the window."""

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)

        self._lbl = QLabel(self)
        self._lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._lbl.setStyleSheet(
            "color:white; font-size:12px; font-weight:bold; padding:0 4px;"
        )

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide)

        self.setStyleSheet(
            "background:#c0392b; border-radius:8px;"
        )
        self.hide()

    def show_message(self, msg: str, ms: int = 2800):
        self._lbl.setText(msg)
        self._lbl.adjustSize()
        w = max(self._lbl.width() + 32, 260)
        h = 36
        self.setFixedSize(w, h)
        self._lbl.setFixedSize(w, h)

        # Centre horizontally, sit just above the tray
        pw = self.parent().width()
        ph = self.parent().height()
        self.move((pw - w) // 2, ph - h - 170)
        self.show()
        self.raise_()
        self._timer.start(ms)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setBrush(QColor("#c0392b"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(self.rect(), 8, 8)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Video Compare")
        self.resize(1280, 840)
        self.setAcceptDrops(True)

        self._vm   = VideoManager()
        self._sync = SyncController()

        self._setup_ui()
        self._connect_signals()

    # ── layout ────────────────────────────────────────────────────────────────
    def _setup_ui(self):
        root = QWidget()
        self.setCentralWidget(root)
        vbox = QVBoxLayout(root)
        vbox.setContentsMargins(0, 0, 0, 0)
        vbox.setSpacing(0)

        # panels row
        panel_wrap = QWidget()
        panel_wrap.setStyleSheet("background:#1a1a1a;")
        hbox = QHBoxLayout(panel_wrap)
        hbox.setContentsMargins(12, 12, 12, 8)
        hbox.setSpacing(12)

        self._left  = VideoPanel("left")
        self._right = VideoPanel("right")
        hbox.addWidget(self._left)
        hbox.addWidget(self._right)
        vbox.addWidget(panel_wrap, 1)

        # shared controls
        self._controls = SharedControls()
        vbox.addWidget(self._controls)

        # video tray
        self._tray = VideoTray()
        vbox.addWidget(self._tray)

        self.setStyleSheet("QMainWindow{background:#1a1a1a;}")

        self._sync.register_panel("left",  self._left)
        self._sync.register_panel("right", self._right)

        # toast — lives on the central widget so it floats over everything
        self._toast = _Toast(root)

    # ── signal wiring ─────────────────────────────────────────────────────────
    def _connect_signals(self):
        # tray ↔ video manager
        self._tray.video_added.connect(self._vm.add_video)
        self._tray.video_removed.connect(self._vm.remove_video)
        self._tray.limit_reached.connect(
            lambda: self._toast.show_message(
                "Maximum 4 videos — remove one to add another"
            )
        )

        # video manager → panels
        self._vm.slot_changed.connect(self._on_slot_changed)

        # panel play buttons
        self._left.play_clicked.connect(
            lambda ctrl: self._on_panel_play("left", ctrl)
        )
        self._right.play_clicked.connect(
            lambda ctrl: self._on_panel_play("right", ctrl)
        )

        # panel direct drops
        self._left.file_dropped.connect(self._on_panel_drop)
        self._right.file_dropped.connect(self._on_panel_drop)

        # shared controls
        self._controls.play_pause_clicked.connect(self._on_play_pause)

        # Ctrl+scroll zoom — skip originating panel to avoid re-zooming
        self._left.zoom_changed.connect(
            lambda f: self._sync.set_zoom_all(f, skip_slot="left")
        )
        self._right.zoom_changed.connect(
            lambda f: self._sync.set_zoom_all(f, skip_slot="right")
        )

        # Panel timeline seek → sync other linked panels
        self._left.seek_requested.connect(
            lambda ms: self._sync.seek_all(ms, skip_slot="left")
        )
        self._right.seek_requested.connect(
            lambda ms: self._sync.seek_all(ms, skip_slot="right")
        )

    # ── handlers ──────────────────────────────────────────────────────────────
    def _on_slot_changed(self, slot: str, path: str):
        panel = self._left if slot == "left" else self._right
        if path:
            panel.load_video(path)
        else:
            panel.clear_video()

    def _on_play_pause(self):
        any_playing = self._left.is_playing() or self._right.is_playing()
        if any_playing:
            self._sync.pause_all()
            self._controls.set_playing(False)
        else:
            self._sync.play_all()
            self._controls.set_playing(True)

    def _on_panel_play(self, slot: str, is_ctrl: bool):
        panel = self._left if slot == "left" else self._right
        if is_ctrl:
            new_linked = not self._sync.is_linked(slot)
            self._sync.set_linked(slot, new_linked)
            panel.set_linked(new_linked)
            if not new_linked:
                if panel.is_playing():
                    self._sync.pause_one(slot)
                else:
                    self._sync.play_one(slot)
        else:
            self._on_play_pause()

    def _on_panel_drop(self, path: str, slot: str):
        if not self._tray.has_video(path):
            self._tray.add_video(path)
        self._vm.assign_to_slot(slot, path)

    # ── window-level drag & drop ──────────────────────────────────────────────
    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent):
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            if os.path.isfile(path):
                self._tray.add_video(path)
        event.acceptProposedAction()
