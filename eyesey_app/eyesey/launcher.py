from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pygame

from .color_palettes import abcd_palettes
from .modes import ModeManager
from .presets import PresetManager


@dataclass
class SceneEntry:
    mode_name: str
    slot: int
    path: Path


class Launcher:
    def __init__(
        self,
        modes: ModeManager,
        presets: PresetManager,
        scenes_path: Path,
        font: pygame.font.Font,
    ) -> None:
        self.modes = modes
        self.presets = presets
        self.scenes_path = scenes_path
        self.font = font

        self.tabs = ["Modes", "Scenes", "Settings"]
        self.tab_index = 0
        self.mode_index = 0
        self.scene_index = 0
        self.settings_index = 0

        self._mode_previews: Dict[str, pygame.Surface] = {}
        self._scene_entries: List[SceneEntry] = []

        self._grid_cols = 4
        self._thumb_w = 220
        self._thumb_h = 140

        self._left_width = 240
        self._bg = (10, 10, 10)
        self._panel_bg = (34, 34, 34)
        self._text = (220, 220, 220)
        self._muted = (160, 160, 160)
        self._accent = (255, 0, 255)

    def refresh_scenes(self) -> None:
        self._scene_entries = []
        if not self.scenes_path.exists():
            return
        for mode_dir in sorted(self.scenes_path.iterdir(), key=lambda p: p.name.lower()):
            if not mode_dir.is_dir():
                continue
            for scene_file in sorted(mode_dir.glob("scene-*.json")):
                try:
                    slot = int(scene_file.stem.replace("scene-", ""))
                except ValueError:
                    continue
                self._scene_entries.append(SceneEntry(mode_name=mode_dir.name, slot=slot, path=scene_file))

    def current_tab(self) -> str:
        return self.tabs[self.tab_index]

    def set_tab(self, delta: int) -> None:
        self.tab_index = (self.tab_index + delta) % len(self.tabs)

    def set_mode_index_from_knobs(self, knob_x: float, knob_y: float) -> None:
        if not self.modes.modes:
            return
        cols = self._grid_cols
        rows = max(1, (len(self.modes.modes) + cols - 1) // cols)
        col = min(cols - 1, max(0, int(knob_x * cols)))
        row = min(rows - 1, max(0, int(knob_y * rows)))
        idx = row * cols + col
        if idx < len(self.modes.modes):
            self.mode_index = idx

    def set_scene_index_from_knobs(self, knob_x: float, knob_y: float) -> None:
        if not self._scene_entries:
            return
        cols = self._grid_cols
        rows = max(1, (len(self._scene_entries) + cols - 1) // cols)
        col = min(cols - 1, max(0, int(knob_x * cols)))
        row = min(rows - 1, max(0, int(knob_y * rows)))
        idx = row * cols + col
        if idx < len(self._scene_entries):
            self.scene_index = idx

    def load_preview(self, mode_name: str, mode_path: Path) -> Optional[pygame.Surface]:
        if mode_name in self._mode_previews:
            return self._mode_previews[mode_name]
        preview = None
        for ext in ("jpg", "png"):
            candidate = mode_path / f"preview.{ext}"
            if candidate.exists():
                try:
                    preview = pygame.image.load(str(candidate)).convert()
                except Exception:
                    preview = None
                break
        if preview is None:
            preview = pygame.Surface((self._thumb_w, self._thumb_h))
            preview.fill((30, 30, 30))
            label = self.font.render(mode_name[:16], True, (200, 200, 200))
            preview.blit(label, (8, 8))
        self._mode_previews[mode_name] = preview
        return preview

    def draw_tabs(self, surface: pygame.Surface, x: int, y: int) -> None:
        for i, tab in enumerate(self.tabs):
            active = i == self.tab_index
            color = self._text if active else self._muted
            label = self.font.render(tab, True, color)
            rect = pygame.Rect(x, y, label.get_width() + 12, label.get_height() + 6)
            pygame.draw.rect(surface, (68, 68, 68) if active else (48, 48, 48), rect)
            if active:
                pygame.draw.rect(surface, self._accent, rect, 2)
            surface.blit(label, (x + 6, y + 3))
            x += rect.width + 6

    def _draw_list(
        self,
        surface: pygame.Surface,
        items: List[str],
        selected_index: int,
        x: int,
        y: int,
        width: int,
        height: int,
    ) -> None:
        line_h = 20
        max_lines = max(1, height // line_h)
        if not items:
            label = self.font.render("(none)", True, self._muted)
            surface.blit(label, (x, y))
            return
        start = max(0, min(selected_index - max_lines // 2, max(0, len(items) - max_lines)))
        end = min(len(items), start + max_lines)
        for row, idx in enumerate(range(start, end)):
            item_y = y + row * line_h
            active = idx == selected_index
            if active:
                pygame.draw.rect(surface, (64, 64, 64), (x - 4, item_y - 2, width - 8, line_h))
                pygame.draw.rect(surface, self._accent, (x - 4, item_y - 2, width - 8, line_h), 1)
            color = self._text if active else self._muted
            label_text = items[idx]
            label = self.font.render(label_text, True, color)
            surface.blit(label, (x, item_y))

    def draw_left_panel(self, surface: pygame.Surface, settings_items: List[Tuple[str, str]]) -> None:
        panel_rect = pygame.Rect(0, 0, self._left_width, surface.get_height())
        pygame.draw.rect(surface, self._panel_bg, panel_rect)
        self.draw_tabs(surface, 12, 10)
        y = 46
        if self.current_tab() == "Modes":
            items = [mode.name for mode in self.modes.modes]
            self._draw_list(surface, items, self.mode_index, 12, y, self._left_width - 12, surface.get_height() - y - 12)
        elif self.current_tab() == "Scenes":
            items = [f"{scene.mode_name} / Scene {scene.slot:02d}" for scene in self._scene_entries]
            self._draw_list(surface, items, self.scene_index, 12, y, self._left_width - 12, surface.get_height() - y - 12)
        else:
            items = [f"{label}: {value}" for label, value in settings_items]
            self._draw_list(surface, items, self.settings_index, 12, y, self._left_width - 12, surface.get_height() - y - 12)

    def draw_modes(self, surface: pygame.Surface) -> None:
        if not self.modes.modes:
            surface.blit(self.font.render("No modes found", True, (255, 80, 80)), (self._left_width + 20, 80))
            return
        margin_x = self._left_width + 20
        margin_y = 80
        gap = 20
        available_w = max(1, surface.get_width() - margin_x - 20)
        cols = max(1, min(self._grid_cols, available_w // (self._thumb_w + gap)))
        self._grid_cols = max(1, cols)
        for idx, mode in enumerate(self.modes.modes):
            row = idx // cols
            col = idx % cols
            x = margin_x + col * (self._thumb_w + gap)
            y = margin_y + row * (self._thumb_h + 40)
            preview = self.load_preview(mode.name, mode.path)
            if preview:
                preview_scaled = pygame.transform.scale(preview, (self._thumb_w, self._thumb_h))
                surface.blit(preview_scaled, (x, y))
            name = self.font.render(mode.name, True, (220, 220, 220))
            surface.blit(name, (x, y + self._thumb_h + 6))
            if idx == self.mode_index:
                pygame.draw.rect(surface, self._accent, (x - 4, y - 4, self._thumb_w + 8, self._thumb_h + 8), 2)

    def draw_scenes(self, surface: pygame.Surface) -> None:
        if not self._scene_entries:
            surface.blit(self.font.render("No scenes saved", True, (200, 200, 200)), (self._left_width + 20, 80))
            return
        margin_x = self._left_width + 20
        margin_y = 80
        gap = 20
        thumb_w = self._thumb_w
        thumb_h = 80
        available_w = max(1, surface.get_width() - margin_x - 20)
        cols = max(1, min(self._grid_cols, available_w // (thumb_w + gap)))
        self._grid_cols = max(1, cols)
        for idx, scene in enumerate(self._scene_entries):
            row = idx // cols
            col = idx % cols
            x = margin_x + col * (thumb_w + gap)
            y = margin_y + row * (thumb_h + 40)
            rect = pygame.Rect(x, y, thumb_w, thumb_h)
            pygame.draw.rect(surface, (30, 30, 30), rect)
            label = self.font.render(f"{scene.mode_name}", True, (220, 220, 220))
            surface.blit(label, (x + 8, y + 8))
            label2 = self.font.render(f"Scene {scene.slot:02d}", True, (180, 180, 180))
            surface.blit(label2, (x + 8, y + 30))
            if idx == self.scene_index:
                pygame.draw.rect(surface, self._accent, rect, 2)

    def draw_settings(
        self,
        surface: pygame.Surface,
        settings_items: List[Tuple[str, str]],
    ) -> None:
        x = self._left_width + 20
        y = 80
        for idx, (label, value) in enumerate(settings_items):
            color = self._accent if idx == self.settings_index else self._text
            text = self.font.render(f"{label}: {value}", True, color)
            surface.blit(text, (x, y))
            y += 24

    def draw(
        self,
        surface: pygame.Surface,
        settings_items: List[Tuple[str, str]],
    ) -> None:
        surface.fill(self._bg)
        self.draw_left_panel(surface, settings_items)
        if self.current_tab() == "Modes":
            self.draw_modes(surface)
        elif self.current_tab() == "Scenes":
            self.draw_scenes(surface)
        else:
            self.draw_settings(surface, settings_items)

    def select_current_mode(self) -> Optional[int]:
        if not self.modes.modes:
            return None
        return self.mode_index

    def select_current_scene(self) -> Optional[SceneEntry]:
        if not self._scene_entries:
            return None
        return self._scene_entries[self.scene_index]

    def adjust_settings_index(self, delta: int, total: int) -> None:
        if total <= 0:
            self.settings_index = 0
            return
        self.settings_index = (self.settings_index + delta) % total

    def set_settings_index_from_knob(self, knob_val: float, total: int) -> None:
        if total <= 0:
            self.settings_index = 0
            return
        self.settings_index = min(total - 1, max(0, int(knob_val * total)))

    def palette_name(self, index: int) -> str:
        if not abcd_palettes:
            return str(index)
        index = index % len(abcd_palettes)
        return abcd_palettes[index]["name"]
