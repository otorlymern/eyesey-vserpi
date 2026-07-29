from __future__ import annotations

from typing import List, Optional, Tuple

import pygame


class OverlayUI:
    def __init__(self, font: pygame.font.Font) -> None:
        self.font = font
        self.show = True
        self._last_error: Optional[str] = None

    def toggle(self) -> None:
        self.show = not self.show

    def render_text(self, surface: pygame.Surface, text: str, pos: Tuple[int, int], color=(255, 255, 255)) -> None:
        image = self.font.render(text, True, color)
        surface.blit(image, pos)

    def draw_audio_meter(self, surface: pygame.Surface, pos: Tuple[int, int], size: Tuple[int, int], level: float) -> None:
        x, y = pos
        w, h = size
        pygame.draw.rect(surface, (40, 40, 40), (x, y, w, h))
        fill = max(0, min(1.0, level))
        pygame.draw.rect(surface, (50, 220, 80), (x, y, int(w * fill), h))

    def draw(
        self,
        surface: pygame.Surface,
        mode_name: str,
        fps: float,
        rms: float,
        knobs: List[float],
        buttons: List[int],
        midi_active: bool,
        audio_error: Optional[str],
        midi_error: Optional[str],
        auto_clear: bool,
    ) -> None:
        if not self.show:
            return

        x = 10
        y = 10
        self.render_text(surface, f"Mode: {mode_name}", (x, y))
        y += 20
        self.render_text(surface, f"FPS: {fps:.1f}", (x, y))
        y += 20
        self.render_text(surface, f"Audio RMS: {rms:.3f}", (x, y))
        y += 20
        self.draw_audio_meter(surface, (x, y), (160, 10), rms * 3.5)
        y += 20
        self.render_text(surface, "Knobs: " + ", ".join(f"{k:.2f}" for k in knobs[:4]), (x, y))
        y += 20
        self.render_text(surface, f"Knob5 (BG): {knobs[4]:.2f}", (x, y))
        y += 20
        self.render_text(surface, "Buttons: " + ", ".join(str(b) for b in buttons), (x, y))
        y += 20
        self.render_text(surface, f"MIDI: {'ON' if midi_active else '...'}", (x, y))
        y += 20
        self.render_text(surface, f"Auto Clear: {'ON' if auto_clear else 'PERSIST'}", (x, y))
        y += 20

        if audio_error:
            self.render_text(surface, f"Audio error: {audio_error}", (x, y), (255, 120, 120))
            y += 20
        if midi_error:
            self.render_text(surface, f"MIDI error: {midi_error}", (x, y), (255, 120, 120))
            y += 20


class DeviceSelector:
    def __init__(self, font: pygame.font.Font) -> None:
        self.font = font
        self.active = False
        self.items: List[str] = []
        self.selected = 0

    def open(self, items: List[str]) -> None:
        self.items = items
        self.selected = 0
        self.active = True

    def close(self) -> None:
        self.active = False

    def move(self, delta: int) -> None:
        if not self.items:
            return
        self.selected = (self.selected + delta) % len(self.items)

    def render(self, surface: pygame.Surface) -> None:
        if not self.active:
            return
        w, h = surface.get_size()
        panel = pygame.Surface((w * 0.8, h * 0.6))
        panel.fill((20, 20, 20))
        panel.set_alpha(230)
        px = int(w * 0.1)
        py = int(h * 0.2)
        surface.blit(panel, (px, py))
        y = py + 20
        title = self.font.render("Select Audio Input Device", True, (255, 255, 255))
        surface.blit(title, (px + 20, y))
        y += 30
        for i, item in enumerate(self.items):
            color = (255, 220, 120) if i == self.selected else (200, 200, 200)
            text = self.font.render(item, True, color)
            surface.blit(text, (px + 20, y))
            y += 22
