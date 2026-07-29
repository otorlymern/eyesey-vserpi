from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Tuple

from .color_palettes import abcd_palettes

Color = Tuple[int, int, int]


@dataclass
class EyeseyAPI:
    xres: int
    yres: int
    screen: object
    mode_root: str

    knob_values: List[float] = field(default_factory=lambda: [0.2, 0.2, 0.2, 0.2, 0.2])
    button_values: List[int] = field(default_factory=lambda: [0, 0, 0, 0])

    audio_in: List[float] = field(default_factory=lambda: [0.0] * 100)
    audio_in_r: List[float] = field(default_factory=lambda: [0.0] * 100)
    audio_peak: float = 0.0
    audio_peak_r: float = 0.0
    audio_rms: float = 0.0
    fft: List[float] = field(default_factory=lambda: [0.0] * 64)
    trig: bool = False
    audio_trig: bool = False

    midi_notes: List[int] = field(default_factory=lambda: [0] * 128)
    midi_note_new: bool = False
    midi_cc: List[int] = field(default_factory=lambda: [0] * 128)
    midi_clock: int = 0

    fg_palette: int = 0
    bg_palette: int = 0
    bg_color: Color = (0, 0, 0)
    auto_clear: bool = True

    color_lfo_index: float = 0.0
    color_lfo_inc: float = 0.0

    def set_mode_root(self, path: Path) -> None:
        root = str(path)
        if not root.endswith("/"):
            root += "/"
        self.mode_root = root

    def set_resolution(self, w: int, h: int) -> None:
        self.xres = w
        self.yres = h

    @property
    def knob1(self) -> float:
        return self.knob_values[0]

    @knob1.setter
    def knob1(self, v: float) -> None:
        self.knob_values[0] = v

    @property
    def knob2(self) -> float:
        return self.knob_values[1]

    @knob2.setter
    def knob2(self, v: float) -> None:
        self.knob_values[1] = v

    @property
    def knob3(self) -> float:
        return self.knob_values[2]

    @knob3.setter
    def knob3(self, v: float) -> None:
        self.knob_values[2] = v

    @property
    def knob4(self) -> float:
        return self.knob_values[3]

    @knob4.setter
    def knob4(self, v: float) -> None:
        self.knob_values[3] = v

    @property
    def knob5(self) -> float:
        return self.knob_values[4]

    @knob5.setter
    def knob5(self, v: float) -> None:
        self.knob_values[4] = v

    @property
    def button1(self) -> int:
        return self.button_values[0]

    @property
    def button2(self) -> int:
        return self.button_values[1]

    @property
    def button3(self) -> int:
        return self.button_values[2]

    @property
    def button4(self) -> int:
        return self.button_values[3]

    def get_color_from_phase(self, val: float, palette_index: int) -> Color:
        t = float(val)
        ci = palette_index % len(abcd_palettes)
        pal = abcd_palettes[ci]
        a, b, c, d = pal["a"], pal["b"], pal["c"], pal["d"]
        color = [
            a[i] + b[i] * math.cos(6.283185 * (c[i] * t + d[i]))
            for i in range(3)
        ]
        return (
            int(max(0, min(1, color[0])) * 255),
            int(max(0, min(1, color[1])) * 255),
            int(max(0, min(1, color[2])) * 255),
        )

    def color_picker(self, val: float) -> Color:
        if self.fg_palette == 0:
            return self.color_picker_original(val)
        return self.get_color_from_phase(val, self.fg_palette)

    def color_picker_bg(self, val: float) -> Color:
        if self.bg_palette == 0:
            self.bg_color = self.color_picker_bg_original(val)
        else:
            self.bg_color = self.get_color_from_phase(val, self.bg_palette)
        return self.bg_color

    def color_picker_lfo(self, knob_val: float, inc_amt: float = 0.1) -> Color:
        self.color_lfo_index = (self.color_lfo_index + self.color_lfo_inc) % 2
        if knob_val <= 0.5:
            return self.color_picker((knob_val * 2) % 1)
        self.color_lfo_inc = (knob_val - 0.5) * 2 * inc_amt
        if self.color_lfo_index <= 1:
            return self.color_picker(self.color_lfo_index)
        return self.color_picker(2 - self.color_lfo_index)

    def color_picker_original(self, val: float) -> Color:
        c = float(val)
        rando = random.randrange(0, 2)
        color = (rando * 255, rando * 255, rando * 255)
        if c > 0.02:
            rando = random.randrange(0, 255)
            color = (rando, rando, rando)
        if c > 0.04:
            color = (50, 50, 50)
        if c > 0.06:
            color = (100, 100, 100)
        if c > 0.08:
            color = (150, 150, 150)
        if c > 0.10:
            color = (150, 150, 150)
        if c > 0.12:
            color = (200, 200, 200)
        if c > 0.14:
            color = (250, 250, 250)
        if c > 0.16:
            r = math.sin(c * 2 * math.pi) * 0.5 + 0.5
            g = math.sin(c * 4 * math.pi) * 0.5 + 0.5
            b = math.sin(c * 8 * math.pi) * 0.5 + 0.5
            color = (int(r * 255), int(g * 255), int(b * 255))
        if c > 0.96:
            color = (
                random.randrange(0, 255),
                random.randrange(0, 255),
                random.randrange(0, 255),
            )
        if c > 0.98:
            r = random.randrange(0, 2) * 255
            g = random.randrange(0, 2) * 255
            b = random.randrange(0, 2) * 255
            color = (r, g, b)
        return color

    def color_picker_bg_original(self, val: float) -> Color:
        c = float(val)
        r = (1 - (math.cos(c * 3 * math.pi) * 0.5 + 0.5)) * c
        g = (1 - (math.cos(c * 7 * math.pi) * 0.5 + 0.5)) * c
        b = (1 - (math.cos(c * 11 * math.pi) * 0.5 + 0.5)) * c
        return (int(r * 255), int(g * 255), int(b * 255))
