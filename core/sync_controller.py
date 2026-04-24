from PySide6.QtCore import QObject


class SyncController(QObject):
    def __init__(self):
        super().__init__()
        self._panels = {}
        self._linked = {"left": True, "right": True}

    def register_panel(self, slot: str, panel):
        self._panels[slot] = panel

    def set_linked(self, slot: str, linked: bool):
        self._linked[slot] = linked

    def is_linked(self, slot: str) -> bool:
        return self._linked.get(slot, True)

    def play_all(self):
        for slot, panel in self._panels.items():
            if self._linked[slot] and panel.has_video():
                panel.play()

    def pause_all(self):
        for slot, panel in self._panels.items():
            if self._linked[slot] and panel.has_video():
                panel.pause()

    def play_one(self, slot: str):
        if slot in self._panels:
            self._panels[slot].play()

    def pause_one(self, slot: str):
        if slot in self._panels:
            self._panels[slot].pause()

    def seek_all(self, ms: int, skip_slot: str = None):
        for slot, panel in self._panels.items():
            if slot != skip_slot and self._linked[slot] and panel.has_video():
                panel.seek(ms)

    def set_zoom_all(self, factor: float, skip_slot: str = None):
        for slot, panel in self._panels.items():
            if slot != skip_slot:
                panel.set_zoom(factor)
