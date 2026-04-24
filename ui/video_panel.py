import os

from PySide6.QtCore import Qt, Signal, QTimer, QUrl, QEvent
from PySide6.QtGui import QFont
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtWidgets import (
    QApplication, QHBoxLayout, QLabel, QPushButton,
    QScrollArea, QSlider, QVBoxLayout, QWidget,
)

_PLAY_BTN_LINKED = (
    "QPushButton{background:#4a90d9;color:white;border:none;"
    "border-radius:4px;padding:0 14px;font-size:12px;}"
    "QPushButton:hover{background:#5aa0e9;}"
)
_PLAY_BTN_FREE = (
    "QPushButton{background:#c07020;color:white;border:none;"
    "border-radius:4px;padding:0 14px;font-size:12px;}"
    "QPushButton:hover{background:#d08030;}"
)
_SLIDER_STYLE = """
    QSlider::groove:horizontal { background:#444; height:4px; border-radius:2px; }
    QSlider::handle:horizontal {
        background:#4a90d9; width:12px; height:12px;
        margin:-4px 0; border-radius:6px;
    }
    QSlider::sub-page:horizontal { background:#4a90d9; border-radius:2px; }
"""

_ZOOM_STEP = 1.15
_ZOOM_MIN  = 0.2
_ZOOM_MAX  = 8.0


class VideoPanel(QWidget):
    play_clicked   = Signal(bool)      # True = Ctrl held
    file_dropped   = Signal(str, str)  # path, slot
    zoom_changed   = Signal(float)     # new zoom factor (for sync)
    seek_requested = Signal(int)       # ms — user scrubbed this panel's timeline

    def __init__(self, slot: str, parent=None):
        super().__init__(parent)
        self.slot = slot
        self._zoom         = 1.0
        self._loaded       = False
        self._duration     = 1
        self._user_seeking = False
        self._panning      = False
        self._pan_start    = None
        self._pan_scroll   = (0, 0)
        self.setObjectName("panel")
        self.setAcceptDrops(True)
        self._setup_ui()
        self._setup_player()

    # ── UI construction ───────────────────────────────────────────────────────
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(4)

        # title
        self._title = QLabel(f"{self.slot.capitalize()} — drop a video here")
        self._title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        f = QFont(); f.setBold(True)
        self._title.setFont(f)
        self._title.setStyleSheet("color:#aaa;")
        layout.addWidget(self._title)

        # scroll area + video widget
        self._scroll = QScrollArea()
        self._scroll.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._scroll.setWidgetResizable(False)
        self._scroll.setStyleSheet("background:#111; border:none;")

        self._vw = QVideoWidget()
        self._vw.setStyleSheet("background:#111;")
        self._scroll.setWidget(self._vw)
        layout.addWidget(self._scroll, 1)

        # allow children to accept drops so the event filter can intercept them
        self._scroll.setAcceptDrops(True)
        self._scroll.viewport().setAcceptDrops(True)
        self._vw.setAcceptDrops(True)

        # one event filter handles zoom, pan, and drag-drop for all children
        self._scroll.installEventFilter(self)
        self._scroll.viewport().installEventFilter(self)
        self._vw.installEventFilter(self)

        # ── individual timeline ───────────────────────────────────────────────
        tl = QHBoxLayout()
        tl.setContentsMargins(0, 2, 0, 0)
        tl.setSpacing(4)

        self._pos_lbl = QLabel("0:00")
        self._pos_lbl.setStyleSheet("color:#aaa; font-size:11px;")
        self._pos_lbl.setFixedWidth(36)

        self._timeline = QSlider(Qt.Orientation.Horizontal)
        self._timeline.setRange(0, 10000)
        self._timeline.setStyleSheet(_SLIDER_STYLE)
        self._timeline.sliderPressed.connect(
            lambda: setattr(self, "_user_seeking", True)
        )
        self._timeline.sliderMoved.connect(self._on_seek_move)
        self._timeline.sliderReleased.connect(self._on_seek_release)

        self._dur_lbl = QLabel("0:00")
        self._dur_lbl.setStyleSheet("color:#aaa; font-size:11px;")
        self._dur_lbl.setFixedWidth(36)
        self._dur_lbl.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )

        tl.addWidget(self._pos_lbl)
        tl.addWidget(self._timeline, 1)
        tl.addWidget(self._dur_lbl)
        layout.addLayout(tl)

        # ── play button row ───────────────────────────────────────────────────
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)

        self._link_lbl = QLabel("🔗")
        self._link_lbl.setToolTip("Synced — Ctrl+Click to play individually")
        self._link_lbl.setStyleSheet("font-size:14px;")

        self._play_btn = QPushButton("▶")
        self._play_btn.setFixedSize(34, 28)
        self._play_btn.setStyleSheet(_PLAY_BTN_LINKED)
        self._play_btn.setToolTip(
            "Play / Pause\n"
            "Ctrl+Click = individual playback\n"
            "Ctrl+Scroll = zoom  |  Ctrl+Drag = pan"
        )
        self._play_btn.clicked.connect(self._on_play_clicked)

        row.addStretch()
        row.addWidget(self._link_lbl)
        row.addWidget(self._play_btn)
        row.addStretch()
        layout.addLayout(row)

        self._update_border(linked=True)

    def _setup_player(self):
        self.player = QMediaPlayer()
        self._audio = QAudioOutput()
        self.player.setAudioOutput(self._audio)
        self.player.setVideoOutput(self._vw)
        self.player.playbackStateChanged.connect(self._on_state_changed)
        self.player.durationChanged.connect(self._on_duration_changed)
        self.player.positionChanged.connect(self._on_position_changed)

    # ── public API ────────────────────────────────────────────────────────────
    def load_video(self, path: str):
        self._loaded = True
        self.player.setSource(QUrl.fromLocalFile(path))
        self._title.setText(os.path.basename(path))
        self._title.setStyleSheet("color:#ddd;")
        QTimer.singleShot(100, self._update_video_size)

    def clear_video(self):
        self._loaded = False
        self.player.setSource(QUrl())
        self._title.setText(f"{self.slot.capitalize()} — drop a video here")
        self._title.setStyleSheet("color:#aaa;")
        self._pos_lbl.setText("0:00")
        self._dur_lbl.setText("0:00")
        self._timeline.setValue(0)
        self._duration = 1

    def play(self):
        if self._loaded:
            self.player.play()

    def pause(self):
        self.player.pause()

    def seek(self, ms: int):
        if self._loaded:
            self.player.setPosition(ms)

    def get_position(self) -> int:
        return self.player.position()

    def is_playing(self) -> bool:
        return self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState

    def has_video(self) -> bool:
        return self._loaded

    def set_zoom(self, factor: float):
        self._apply_zoom(factor, anchor_vp=None)

    def set_linked(self, linked: bool):
        self._link_lbl.setText("🔗" if linked else "🔓")
        self._link_lbl.setToolTip(
            "Synced — Ctrl+Click to play individually" if linked
            else "Individual — Ctrl+Click to re-sync"
        )
        self._play_btn.setStyleSheet(_PLAY_BTN_LINKED if linked else _PLAY_BTN_FREE)
        self._update_border(linked)

    # ── timeline callbacks ────────────────────────────────────────────────────
    def _on_position_changed(self, ms: int):
        if self._user_seeking:
            return
        self._pos_lbl.setText(self._fmt(ms))
        if self._duration > 0:
            self._timeline.setValue(int(ms * 10000 / self._duration))

    def _on_duration_changed(self, ms: int):
        if ms > 0:
            self._duration = ms
            self._dur_lbl.setText(self._fmt(ms))
        self._update_video_size_deferred()

    def _on_seek_move(self, value: int):
        ms = int(value * self._duration / 10000)
        self._pos_lbl.setText(self._fmt(ms))
        self.player.setPosition(ms)       # seek this panel immediately
        self.seek_requested.emit(ms)      # sync other panels

    def _on_seek_release(self):
        self._user_seeking = False
        ms = int(self._timeline.value() * self._duration / 10000)
        self.player.setPosition(ms)
        self.seek_requested.emit(ms)

    # ── zoom ─────────────────────────────────────────────────────────────────
    def _apply_zoom(self, factor: float, anchor_vp=None):
        vp    = self._scroll.viewport()
        old_w = self._vw.width()
        old_h = self._vw.height()

        base_w = max(vp.width(),  1)
        base_h = max(vp.height(), 1)
        new_w  = max(int(base_w * factor), 10)
        new_h  = max(int(base_h * factor), 10)

        self._zoom = factor

        if old_w <= 0 or old_h <= 0:
            self._vw.setFixedSize(new_w, new_h)
            return

        hbar = self._scroll.horizontalScrollBar()
        vbar = self._scroll.verticalScrollBar()

        ax = float(anchor_vp.x()) if anchor_vp else base_w / 2.0
        ay = float(anchor_vp.y()) if anchor_vp else base_h / 2.0

        rx = (hbar.value() + ax) / old_w
        ry = (vbar.value() + ay) / old_h

        self._vw.setFixedSize(new_w, new_h)

        new_sx = int(max(0, rx * new_w - ax))
        new_sy = int(max(0, ry * new_h - ay))
        QTimer.singleShot(0, lambda: (hbar.setValue(new_sx), vbar.setValue(new_sy)))

    # ── event filter: zoom, pan, drag-drop for scroll area children ───────────
    def eventFilter(self, obj, event):
        t = event.type()

        # Ctrl+Scroll → zoom toward cursor
        if t == QEvent.Type.Wheel:
            if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
                self._handle_zoom_wheel(event)
                return True

        # Ctrl+Left-drag → pan
        if t == QEvent.Type.MouseButtonPress:
            if (event.button() == Qt.MouseButton.LeftButton and
                    event.modifiers() & Qt.KeyboardModifier.ControlModifier):
                self._panning      = True
                self._pan_start    = event.globalPosition().toPoint()
                self._pan_scroll   = (
                    self._scroll.horizontalScrollBar().value(),
                    self._scroll.verticalScrollBar().value(),
                )
                self._scroll.viewport().setCursor(Qt.CursorShape.ClosedHandCursor)
                return True

        if t == QEvent.Type.MouseMove:
            if self._panning:
                delta = event.globalPosition().toPoint() - self._pan_start
                self._scroll.horizontalScrollBar().setValue(
                    self._pan_scroll[0] - delta.x()
                )
                self._scroll.verticalScrollBar().setValue(
                    self._pan_scroll[1] - delta.y()
                )
                return True

        if t == QEvent.Type.MouseButtonRelease:
            if self._panning and event.button() == Qt.MouseButton.LeftButton:
                self._panning = False
                self._scroll.viewport().unsetCursor()
                return True

        # Drag & drop forwarded from child widgets
        if t == QEvent.Type.DragEnter:
            if event.mimeData().hasUrls() or event.mimeData().hasText():
                event.acceptProposedAction()
            return True
        if t == QEvent.Type.DragMove:
            event.acceptProposedAction()
            return True
        if t == QEvent.Type.Drop:
            self._handle_drop(event)
            return True

        return super().eventFilter(obj, event)

    def _handle_zoom_wheel(self, event):
        delta    = event.angleDelta().y()
        step     = _ZOOM_STEP if delta > 0 else 1.0 / _ZOOM_STEP
        new_zoom = max(_ZOOM_MIN, min(_ZOOM_MAX, self._zoom * step))
        if new_zoom == self._zoom:
            return

        vp     = self._scroll.viewport()
        vp_pos = vp.mapFromGlobal(event.globalPosition().toPoint())
        anchor = vp_pos if vp.rect().contains(vp_pos) else None

        self._apply_zoom(new_zoom, anchor_vp=anchor)
        self.zoom_changed.emit(new_zoom)

    def _handle_drop(self, event):
        urls = event.mimeData().urls()
        if urls:
            path = urls[0].toLocalFile()
        elif event.mimeData().hasText():
            path = event.mimeData().text()
        else:
            return
        if os.path.isfile(path):
            self.file_dropped.emit(path, self.slot)
        event.acceptProposedAction()

    # ── internals ─────────────────────────────────────────────────────────────
    def _on_play_clicked(self):
        is_ctrl = bool(
            QApplication.keyboardModifiers() & Qt.KeyboardModifier.ControlModifier
        )
        self.play_clicked.emit(is_ctrl)

    def _on_state_changed(self, state):
        playing = state == QMediaPlayer.PlaybackState.PlayingState
        self._play_btn.setText("⏸" if playing else "▶")

    def _update_border(self, linked: bool):
        color = "#3a3a3a" if linked else "#c07020"
        self.setStyleSheet(
            f"QWidget#panel{{background:#2a2a2a;border-radius:8px;border:2px solid {color};}}"
        )

    def _update_video_size_deferred(self):
        QTimer.singleShot(50, self._update_video_size)

    def _update_video_size(self):
        vp = self._scroll.viewport()
        bw = max(vp.width(),  320)
        bh = max(vp.height(), 180)
        self._vw.setFixedSize(int(bw * self._zoom), int(bh * self._zoom))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        QTimer.singleShot(0, self._update_video_size)

    # ── panel-level drag & drop (for the panel's own border area) ────────────
    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls() or event.mimeData().hasText():
            event.acceptProposedAction()

    def dropEvent(self, event):
        self._handle_drop(event)

    @staticmethod
    def _fmt(ms: int) -> str:
        s = ms // 1000
        return f"{s // 60}:{s % 60:02d}"
