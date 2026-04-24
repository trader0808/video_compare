import os

from PySide6.QtCore import Qt
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import QHBoxLayout, QMainWindow, QVBoxLayout, QWidget

from core.sync_controller import SyncController
from core.video_manager import VideoManager
from ui.shared_controls import SharedControls
from ui.video_panel import VideoPanel
from ui.video_tray import VideoTray


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Video Compare")
        self.resize(1280, 820)
        self.setAcceptDrops(True)

        self._vm = VideoManager()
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
        panel_wrap.setStyleSheet("background:#1e1e1e;")
        hbox = QHBoxLayout(panel_wrap)
        hbox.setContentsMargins(10, 10, 10, 6)
        hbox.setSpacing(10)

        self._left = VideoPanel("left")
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

        self.setStyleSheet("QMainWindow{background:#1e1e1e;}")

        self._sync.register_panel("left", self._left)
        self._sync.register_panel("right", self._right)

    # ── signal wiring ─────────────────────────────────────────────────────────
    def _connect_signals(self):
        # tray ↔ video manager
        self._tray.video_added.connect(self._vm.add_video)
        self._tray.video_removed.connect(self._vm.remove_video)

        # video manager → panels
        self._vm.slot_changed.connect(self._on_slot_changed)

        # panel play buttons
        self._left.play_clicked.connect(lambda ctrl: self._on_panel_play("left", ctrl))
        self._right.play_clicked.connect(lambda ctrl: self._on_panel_play("right", ctrl))

        # panel direct drops
        self._left.file_dropped.connect(self._on_panel_drop)
        self._right.file_dropped.connect(self._on_panel_drop)

        # shared controls
        self._controls.play_pause_clicked.connect(self._on_play_pause)
        self._controls.seek_requested.connect(self._sync.seek_all)

        # Ctrl+scroll zoom on either panel syncs the other (skip originator to avoid re-zooming)
        self._left.zoom_changed.connect(
            lambda f: self._sync.set_zoom_all(f, skip_slot="left")
        )
        self._right.zoom_changed.connect(
            lambda f: self._sync.set_zoom_all(f, skip_slot="right")
        )

        # position → timeline (use left panel as primary clock; fall back to right)
        self._left.player.positionChanged.connect(self._on_position)
        self._right.player.positionChanged.connect(self._on_position_secondary)

        # duration → controls (whichever loads first wins; both update if needed)
        self._left.player.durationChanged.connect(self._controls.set_duration)
        self._right.player.durationChanged.connect(self._controls.set_duration)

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
            # Toggle individual/linked mode for this panel
            new_linked = not self._sync.is_linked(slot)
            self._sync.set_linked(slot, new_linked)
            panel.set_linked(new_linked)
            if not new_linked:
                # Play/pause this panel alone
                if panel.is_playing():
                    self._sync.pause_one(slot)
                else:
                    self._sync.play_one(slot)
        else:
            self._on_play_pause()

    def _on_panel_drop(self, path: str, slot: str):
        if not self._tray.has_video(path):
            self._tray.add_video(path)
        # Override auto-assignment and force into the dropped slot
        self._vm.assign_to_slot(slot, path)

    def _on_position(self, ms: int):
        if self._left.is_playing():
            self._controls.update_position(ms)

    def _on_position_secondary(self, ms: int):
        # Only use right panel's position if left has no video
        if not self._left.has_video() and self._right.is_playing():
            self._controls.update_position(ms)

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
