from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional


@dataclass
class EyeseyConfig:
    window_width: int = 1280
    window_height: int = 720
    fullscreen: bool = False
    fps: int = 60
    modes_path: Optional[str] = None
    scenes_path: Optional[str] = None
    audio_device: Optional[int] = None
    audio_samplerate: int = 48000
    audio_blocksize: int = 1024
    audio_gain: float = 1.0
    audio_trig_high: float = 0.20
    audio_trig_low: float = 0.12
    trigger_source: int = 0
    midi_input: Optional[str] = None
    midi_channel: int = 1
    knob_cc: List[int] = field(default_factory=lambda: [20, 21, 22, 23, 24])
    fg_palette: int = 0
    bg_palette: int = 0
    auto_clear: bool = True


DEFAULT_CONFIG_FILENAME = "config.json"


def user_data_dir() -> Path:
    return Path.home() / ".eyesey"


def load_config(path: Path) -> EyeseyConfig:
    if not path.exists():
        return EyeseyConfig()
    try:
        data = json.loads(path.read_text())
    except Exception:
        return EyeseyConfig()

    cfg = EyeseyConfig()
    for key, value in data.items():
        if hasattr(cfg, key):
            setattr(cfg, key, value)
    return cfg


def save_config(path: Path, cfg: EyeseyConfig) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data: Dict[str, Any] = cfg.__dict__
    path.write_text(json.dumps(data, indent=2))
