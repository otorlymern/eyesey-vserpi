from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional


@dataclass
class Preset:
    knob_values: list
    button_values: list
    fg_palette: int
    bg_palette: int
    auto_clear: bool


class PresetManager:
    def __init__(self, scenes_path: Path) -> None:
        self.scenes_path = scenes_path
        self.scenes_path.mkdir(parents=True, exist_ok=True)

    def _mode_dir(self, mode_name: str) -> Path:
        path = self.scenes_path / mode_name
        path.mkdir(parents=True, exist_ok=True)
        return path

    def save_slot(self, mode_name: str, slot: int, preset: Preset) -> Path:
        mode_dir = self._mode_dir(mode_name)
        path = mode_dir / f"scene-{slot:02d}.json"
        data = {
            "knob_values": preset.knob_values,
            "button_values": preset.button_values,
            "fg_palette": preset.fg_palette,
            "bg_palette": preset.bg_palette,
            "auto_clear": preset.auto_clear,
        }
        path.write_text(json.dumps(data, indent=2))
        return path

    def load_slot(self, mode_name: str, slot: int) -> Optional[Preset]:
        path = self._mode_dir(mode_name) / f"scene-{slot:02d}.json"
        if not path.exists():
            return None
        try:
            data = json.loads(path.read_text())
        except Exception:
            return None
        return Preset(
            knob_values=list(data.get("knob_values", [0.2] * 5)),
            button_values=list(data.get("button_values", [0, 0, 0, 0])),
            fg_palette=int(data.get("fg_palette", 0)),
            bg_palette=int(data.get("bg_palette", 0)),
            auto_clear=bool(data.get("auto_clear", True)),
        )

    def default_pc_map(self) -> Dict[int, int]:
        return {pc: pc + 1 for pc in range(8)}
