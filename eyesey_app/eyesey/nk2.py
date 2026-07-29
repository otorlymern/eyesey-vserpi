from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass(frozen=True)
class NanoKontrol2Map:
    knobs: List[int]
    sliders: List[int]
    solo: List[int]
    mute: List[int]
    rec: List[int]
    transport: Dict[str, int]


NK2_FACTORY_MAP = NanoKontrol2Map(
    knobs=[16, 17, 18, 19, 20, 21, 22, 23],
    sliders=[0, 1, 2, 3, 4, 5, 6, 7],
    solo=[32, 33, 34, 35, 36, 37, 38, 39],
    mute=[48, 49, 50, 51, 52, 53, 54, 55],
    rec=[64, 65, 66, 67, 68, 69, 70, 71],
    transport={
        "track_left": 58,
        "track_right": 59,
        "marker_set": 60,
        "marker_left": 61,
        "marker_right": 62,
        "play": 41,
        "stop": 42,
        "rew": 43,
        "ff": 44,
        "rec": 45,
        "cycle": 46,
    },
)


def looks_like_nk2(name: Optional[str]) -> bool:
    if not name:
        return False
    return "nanokontrol2" in name.lower()
