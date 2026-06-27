import threading
import numpy as np
from faster_whisper import WhisperModel


class Transcriber:
    def __init__(self):
        self._model: WhisperModel | None = None
        self._model_size: str | None = None
        self._lock = threading.Lock()

    @property
    def loaded(self) -> bool:
        return self._model is not None

    def load(self, model_size: str):
        with self._lock:
            self._model = WhisperModel(model_size, device="cpu", compute_type="int8")
            self._model_size = model_size

    def needs_reload(self, model_size: str) -> bool:
        return self._model_size != model_size

    def transcribe(self, audio: np.ndarray, language: str) -> str:
        lang = None if language == "auto" else language
        with self._lock:
            segments, _ = self._model.transcribe(audio, language=lang, beam_size=5)
            return " ".join(s.text for s in segments).strip()

    def try_transcribe(self, audio: np.ndarray, language: str) -> str | None:
        """Транскрибирует только если модель не занята, иначе None."""
        acquired = self._lock.acquire(blocking=False)
        if not acquired:
            return None
        try:
            lang = None if language == "auto" else language
            segments, _ = self._model.transcribe(audio, language=lang, beam_size=3)
            return " ".join(s.text for s in segments).strip()
        finally:
            self._lock.release()
