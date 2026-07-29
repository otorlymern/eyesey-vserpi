from __future__ import annotations

import queue
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class MidiState:
    notes: List[int] = field(default_factory=lambda: [0] * 128)
    cc: List[int] = field(default_factory=lambda: [0] * 128)
    cc_changed: List[int] = field(default_factory=list)
    note_new: bool = False
    clock: int = 0
    clock_counter: int = 0
    last_program: Optional[int] = None
    activity: bool = False


class MidiEngine:
    def __init__(self, input_name: Optional[str] = None, channel: Optional[int] = None) -> None:
        self.input_name = input_name
        self.channel = channel
        self.state = MidiState()
        self._queue: "queue.Queue" = queue.Queue()
        self._port = None
        self._error: Optional[str] = None

    @property
    def error(self) -> Optional[str]:
        return self._error

    def available_inputs(self) -> List[str]:
        try:
            import mido
        except Exception:
            return []
        return list(mido.get_input_names())

    def start(self) -> bool:
        try:
            import mido
        except Exception as exc:
            self._error = f"mido not available: {exc}"
            return False

        def _callback(msg) -> None:
            self._queue.put(msg)

        try:
            if self.input_name:
                self._port = mido.open_input(self.input_name, callback=_callback)
            else:
                self._port = mido.open_input(callback=_callback)
            self._error = None
            return True
        except Exception as exc:
            self._error = str(exc)
            return False

    def stop(self) -> None:
        if self._port is not None:
            try:
                self._port.close()
            except Exception:
                pass
            self._port = None

    def poll(self) -> None:
        self.state.note_new = False
        self.state.activity = False
        self.state.cc_changed = []
        while True:
            try:
                msg = self._queue.get_nowait()
            except queue.Empty:
                break

            self.state.activity = True
            if hasattr(msg, "channel") and self.channel is not None:
                if msg.channel + 1 != self.channel:
                    continue
            if msg.type == "note_on":
                if msg.velocity > 0:
                    self.state.notes[msg.note] = msg.velocity
                    self.state.note_new = True
                else:
                    self.state.notes[msg.note] = 0
            elif msg.type == "note_off":
                self.state.notes[msg.note] = 0
            elif msg.type == "control_change":
                self.state.cc[msg.control] = msg.value
                self.state.cc_changed.append(msg.control)
            elif msg.type == "program_change":
                self.state.last_program = msg.program
            elif msg.type == "clock":
                self.state.clock = (self.state.clock + 1) % 24
                self.state.clock_counter = (self.state.clock_counter + 1) % 384
