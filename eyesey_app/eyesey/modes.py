from __future__ import annotations

import importlib.util
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional


@dataclass
class ModeInfo:
    name: str
    path: Path
    module: Optional[object] = None
    error: Optional[str] = None


class ModeManager:
    def __init__(self, modes_path: Path) -> None:
        self.modes_path = modes_path
        self.modes: List[ModeInfo] = []
        self._mode_index = 0

    def scan(self) -> None:
        self.modes.clear()
        if not self.modes_path.exists():
            return
        for entry in sorted(self.modes_path.iterdir(), key=lambda p: p.name.lower()):
            if not entry.is_dir():
                continue
            main_py = entry / "main.py"
            if main_py.exists():
                self.modes.append(ModeInfo(name=entry.name, path=entry))

    def mode_names(self) -> List[str]:
        return [m.name for m in self.modes]

    def has_modes(self) -> bool:
        return len(self.modes) > 0

    def current(self) -> Optional[ModeInfo]:
        if not self.modes:
            return None
        return self.modes[self._mode_index]

    def set_index(self, index: int) -> Optional[ModeInfo]:
        if not self.modes:
            return None
        self._mode_index = index % len(self.modes)
        return self.current()

    def next(self) -> Optional[ModeInfo]:
        return self.set_index(self._mode_index + 1)

    def prev(self) -> Optional[ModeInfo]:
        return self.set_index(self._mode_index - 1)

    def load_mode(self, mode: ModeInfo) -> Optional[object]:
        module_name = f"eyesey_mode_{mode.name.replace(' ', '_')}"
        if module_name in sys.modules:
            del sys.modules[module_name]

        spec = importlib.util.spec_from_file_location(module_name, mode.path / "main.py")
        if spec is None or spec.loader is None:
            mode.error = "Failed to create module spec"
            mode.module = None
            return None
        module = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(module)
        except Exception as exc:
            mode.error = str(exc)
            mode.module = None
            return None
        mode.module = module
        mode.error = None
        return module
