import threading
import pystray
from assets import tray_icon

_IDLE = tray_icon("#1a73e8")
_REC  = tray_icon("#e53935")
_BUSY = tray_icon("#757575")


class TrayApp:
    def __init__(self, on_toggle, on_show, on_quit):
        self._icon = pystray.Icon(
            "voice-input",
            _BUSY,
            "Voice Input",
            menu=pystray.Menu(
                pystray.MenuItem("Открыть", on_show, default=True),
                pystray.MenuItem("Записать / Стоп", on_toggle),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("Выйти", on_quit),
            ),
        )

    def set_idle(self):
        self._icon.icon = _IDLE
        self._icon.title = "Voice Input — готов"

    def set_recording(self):
        self._icon.icon = _REC
        self._icon.title = "Voice Input — запись..."

    def set_busy(self):
        self._icon.icon = _BUSY
        self._icon.title = "Voice Input — думает..."

    def run_in_thread(self):
        threading.Thread(target=self._icon.run, daemon=True).start()

    def stop(self):
        self._icon.stop()
