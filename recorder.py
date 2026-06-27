import threading
import numpy as np
import sounddevice as sd

SAMPLE_RATE = 16000


class Recorder:
    def __init__(self):
        self._chunks: list[np.ndarray] = []
        self._recording = False
        self._lock = threading.Lock()
        self._stream = sd.InputStream(
            samplerate=SAMPLE_RATE,
            channels=1,
            dtype="float32",
            callback=self._callback,
        )

    @property
    def is_recording(self) -> bool:
        return self._recording

    def start(self):
        with self._lock:
            self._chunks = []
            self._recording = True

    def stop(self) -> np.ndarray | None:
        with self._lock:
            self._recording = False
            return self._merge()

    def peek(self) -> np.ndarray | None:
        with self._lock:
            return self._merge()

    def _merge(self) -> np.ndarray | None:
        if not self._chunks:
            return None
        return np.concatenate(self._chunks).astype(np.float32)

    def open(self):
        self._stream.start()

    def close(self):
        try:
            self._stream.stop()
            self._stream.close()
        except Exception:
            pass

    def _callback(self, indata, frames, time_info, status):
        if self._recording:
            self._chunks.append(indata[:, 0].copy())
