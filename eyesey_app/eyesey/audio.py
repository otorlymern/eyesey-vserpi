from __future__ import annotations

import threading
from dataclasses import dataclass
from typing import List, Optional, Tuple

import numpy as np


@dataclass
class AudioAnalysis:
    scope: List[float]
    rms: float
    peak: float
    fft: List[float]
    trigger: bool


class AudioEngine:
    def __init__(
        self,
        samplerate: int = 48000,
        blocksize: int = 1024,
        device: Optional[int] = None,
        gain: float = 1.0,
        trig_high: float = 0.20,
        trig_low: float = 0.12,
    ) -> None:
        self.samplerate = samplerate
        self.blocksize = blocksize
        self.device = device
        self.gain = gain
        self.trig_high = trig_high
        self.trig_low = trig_low

        self._ring_size = 4096
        self._ring = np.zeros(self._ring_size, dtype=np.float32)
        self._write_idx = 0
        self._lock = threading.Lock()

        self._stream = None
        self._error: Optional[str] = None
        self._trigger_state = False
        self._last_trigger = False

    @property
    def error(self) -> Optional[str]:
        return self._error

    def available_input_devices(self) -> List[Tuple[int, str]]:
        try:
            import sounddevice as sd
        except Exception:
            return []
        devices = []
        for i, dev in enumerate(sd.query_devices()):
            if dev.get("max_input_channels", 0) > 0:
                devices.append((i, dev.get("name", f"Device {i}")))
        return devices

    def start(self) -> bool:
        try:
            import sounddevice as sd
        except Exception as exc:
            self._error = f"sounddevice not available: {exc}"
            return False

        def callback(indata, frames, time_info, status) -> None:
            if status:
                return
            data = np.array(indata, dtype=np.float32)
            if data.ndim > 1:
                data = data.mean(axis=1)
            with self._lock:
                idx = self._write_idx
                n = len(data)
                if n >= self._ring_size:
                    data = data[-self._ring_size :]
                    n = len(data)
                end = idx + n
                if end <= self._ring_size:
                    self._ring[idx:end] = data
                else:
                    first = self._ring_size - idx
                    self._ring[idx:] = data[:first]
                    self._ring[: end - self._ring_size] = data[first:]
                self._write_idx = (idx + n) % self._ring_size

        try:
            self._stream = sd.InputStream(
                samplerate=self.samplerate,
                blocksize=self.blocksize,
                device=self.device,
                channels=1,
                dtype="float32",
                callback=callback,
            )
            self._stream.start()
            self._error = None
            return True
        except Exception as exc:
            self._error = str(exc)
            self._stream = None
            return False

    def stop(self) -> None:
        if self._stream is not None:
            try:
                self._stream.stop()
                self._stream.close()
            except Exception:
                pass
            self._stream = None

    def _get_recent(self, size: int) -> np.ndarray:
        with self._lock:
            idx = self._write_idx
            if size >= self._ring_size:
                return self._ring.copy()
            start = idx - size
            if start >= 0:
                return self._ring[start:idx].copy()
            return np.concatenate((self._ring[start:], self._ring[:idx])).copy()

    def analyze(self) -> AudioAnalysis:
        samples = self._get_recent(2048)
        if samples.size == 0:
            scope = [0.0] * 100
            return AudioAnalysis(scope=scope, rms=0.0, peak=0.0, fft=[0.0] * 64, trigger=False)

        samples = samples * self.gain
        rms = float(np.sqrt(np.mean(samples ** 2)))
        peak = float(np.max(np.abs(samples)))

        window = np.hanning(samples.size)
        fft_vals = np.abs(np.fft.rfft(samples * window))
        if fft_vals.size > 0:
            fft_vals = fft_vals / (np.max(fft_vals) + 1e-6)
        fft = fft_vals[:64].tolist() if fft_vals.size >= 64 else fft_vals.tolist()

        scope = np.interp(
            np.linspace(0, samples.size - 1, 100),
            np.arange(samples.size),
            samples,
        ).tolist()

        trigger = False
        if not self._trigger_state and rms >= self.trig_high:
            self._trigger_state = True
            trigger = True
        elif self._trigger_state and rms <= self.trig_low:
            self._trigger_state = False

        self._last_trigger = trigger
        return AudioAnalysis(scope=scope, rms=rms, peak=peak, fft=fft, trigger=trigger)
