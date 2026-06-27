import sys
import threading


def _beep(freq: int, ms: int):
    if sys.platform == "win32":
        import winsound
        winsound.Beep(freq, ms)


def start():
    threading.Thread(target=_beep, args=(880, 80), daemon=True).start()


def stop():
    threading.Thread(target=_beep, args=(660, 80), daemon=True).start()


def error():
    threading.Thread(target=_beep, args=(440, 200), daemon=True).start()
