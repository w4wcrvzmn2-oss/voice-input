import time
import threading

from recorder import Recorder, SAMPLE_RATE
from transcriber import Transcriber

INTERVAL = 2.0
MIN_SECS = 1.2


class StreamingPreview:
    def __init__(self, recorder: Recorder, transcriber: Transcriber, on_update):
        self._recorder = recorder
        self._transcriber = transcriber
        self._on_update = on_update
        self._active = False

    def start(self, language: str):
        self._active = True
        self._language = language
        threading.Thread(target=self._loop, daemon=True).start()

    def stop(self):
        self._active = False

    def _loop(self):
        while self._active:
            time.sleep(INTERVAL)
            if not self._active:
                break

            audio = self._recorder.peek()
            if audio is None or len(audio) < SAMPLE_RATE * MIN_SECS:
                continue

            text = self._transcriber.try_transcribe(audio, self._language)
            if text and self._active:
                self._on_update(text)
