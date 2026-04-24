from PySide6.QtCore import QObject, Signal


class VideoManager(QObject):
    slot_changed = Signal(str, str)  # slot ('left'/'right'), file_path ('' = cleared)

    MAX_VIDEOS = 4

    def __init__(self):
        super().__init__()
        self._slots = {"left": None, "right": None}

    def add_video(self, path: str):
        if self._slots["left"] is None:
            self.assign_to_slot("left", path)
        elif self._slots["right"] is None:
            self.assign_to_slot("right", path)

    def remove_video(self, path: str):
        for slot, assigned in list(self._slots.items()):
            if assigned == path:
                self._slots[slot] = None
                self.slot_changed.emit(slot, "")

    def assign_to_slot(self, slot: str, path: str):
        self._slots[slot] = path
        self.slot_changed.emit(slot, path)

    @property
    def slots(self):
        return dict(self._slots)
