from __future__ import annotations

import argparse
import traceback
from pathlib import Path
from typing import List, Optional, Tuple

import pygame

from .audio import AudioEngine
from .color_palettes import abcd_palettes
from .config import DEFAULT_CONFIG_FILENAME, load_config, save_config, user_data_dir
from .eyesey_api import EyeseyAPI
from .midi import MidiEngine
from .launcher import Launcher
from .modes import ModeManager
from .nk2 import NK2_FACTORY_MAP, looks_like_nk2
from .presets import Preset, PresetManager
from .ui import DeviceSelector, OverlayUI


APP_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = APP_ROOT.parent


def _default_modes_path() -> Path:
    candidates = [
        REPO_ROOT / "EYESY_Modes_Pygame-master",
        REPO_ROOT / "EYESY_Modes_OSv3-main",
    ]
    for path in candidates:
        if path.exists():
            return path
    return REPO_ROOT


def _clamp(val: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, val))


def _wrap_index(idx: int, delta: int, total: int) -> int:
    if total <= 0:
        return 0
    return (idx + delta) % total


def _auto_select_nk2_input() -> Optional[str]:
    try:
        import mido
    except Exception:
        return None
    for name in mido.get_input_names():
        if looks_like_nk2(name):
            return name
    return None


def _first_midi_input() -> Optional[str]:
    try:
        import mido
    except Exception:
        return None
    names = mido.get_input_names()
    return names[0] if names else None


def main() -> int:
    parser = argparse.ArgumentParser(description="Eyesey desktop runtime")
    parser.add_argument("--modes", type=str, help="Path to modes directory")
    parser.add_argument("--fullscreen", action="store_true")
    args = parser.parse_args()

    cfg_path = user_data_dir() / DEFAULT_CONFIG_FILENAME
    cfg = load_config(cfg_path)

    if args.modes:
        cfg.modes_path = args.modes
    if args.fullscreen:
        cfg.fullscreen = True

    modes_path = Path(cfg.modes_path) if cfg.modes_path else _default_modes_path()
    scenes_path = Path(cfg.scenes_path) if cfg.scenes_path else user_data_dir() / "scenes"

    pygame.init()
    pygame.font.init()

    flags = pygame.FULLSCREEN if cfg.fullscreen else 0
    screen = pygame.display.set_mode((cfg.window_width, cfg.window_height), flags)
    pygame.display.set_caption("Eyesey")
    clock = pygame.time.Clock()

    mono_name = pygame.font.match_font("Lucida Console")
    font = pygame.font.Font(mono_name, 16) if mono_name else pygame.font.Font(None, 20)
    overlay = OverlayUI(font)
    device_selector = DeviceSelector(font)

    audio = AudioEngine(
        samplerate=cfg.audio_samplerate,
        blocksize=cfg.audio_blocksize,
        device=cfg.audio_device,
        gain=cfg.audio_gain,
        trig_high=cfg.audio_trig_high,
        trig_low=cfg.audio_trig_low,
    )
    audio_ok = audio.start()

    midi_input = cfg.midi_input or _auto_select_nk2_input() or _first_midi_input()
    midi = MidiEngine(midi_input, channel=cfg.midi_channel)
    midi.start()
    nk2_active = looks_like_nk2(midi_input)

    if not audio_ok:
        devices = audio.available_input_devices()
        device_selector.open([f"{i}: {name}" for i, name in devices])

    modes = ModeManager(modes_path)
    modes.scan()
    if not modes.has_modes():
        print(f"No modes found in {modes_path}")

    current_mode = modes.current()
    api = EyeseyAPI(
        xres=screen.get_width(),
        yres=screen.get_height(),
        screen=screen,
        mode_root=str(modes_path),
    )
    if current_mode:
        api.set_mode_root(current_mode.path)
    api.fg_palette = cfg.fg_palette
    api.bg_palette = cfg.bg_palette

    presets = PresetManager(scenes_path)
    launcher = Launcher(modes, presets, scenes_path, font)
    launcher.refresh_scenes()

    knob_index = 0
    scene_index = 1
    knobs = [0.2, 0.2, 0.2, 0.2, 0.2]
    buttons = [0, 0, 0, 0]
    auto_clear = cfg.auto_clear
    last_nav_knobs = [knobs[0], knobs[1]]

    trigger_sources = [
        "Audio",
        "MIDI Note",
        "Audio or MIDI Note",
        "MIDI Clock 16th",
        "MIDI Clock 8th",
        "MIDI Clock 1/4",
        "MIDI Clock Whole",
    ]
    palette_names = [p.get("name", "Palette") for p in abcd_palettes]

    def recall_preset(slot: int) -> None:
        nonlocal scene_index, auto_clear
        if current_mode is None:
            return
        preset = presets.load_slot(current_mode.name, slot)
        if preset:
            knobs[:] = preset.knob_values
            buttons[:] = preset.button_values
            api.fg_palette = preset.fg_palette
            api.bg_palette = preset.bg_palette
            auto_clear = preset.auto_clear
            scene_index = slot

    def recall_scene_entry(entry) -> None:
        nonlocal current_mode, module
        if entry is None:
            return
        for idx, mode in enumerate(modes.modes):
            if mode.name == entry.mode_name:
                current_mode = modes.set_index(idx)
                module = load_mode(current_mode)
                recall_preset(entry.slot)
                break

    def settings_items() -> List[Tuple[str, str]]:
        return [
            ("Trigger Source", trigger_sources[cfg.trigger_source]),
            ("MIDI Channel", str(cfg.midi_channel)),
            ("Knob 1 CC", str(cfg.knob_cc[0])),
            ("Knob 2 CC", str(cfg.knob_cc[1])),
            ("Knob 3 CC", str(cfg.knob_cc[2])),
            ("Knob 4 CC", str(cfg.knob_cc[3])),
            ("Knob 5 CC", str(cfg.knob_cc[4])),
            ("FG Palette", f"{api.fg_palette}: {launcher.palette_name(api.fg_palette)}"),
            ("BG Palette", f"{api.bg_palette}: {launcher.palette_name(api.bg_palette)}"),
            ("Auto Clear", "ON" if auto_clear else "PERSIST"),
        ]

    def toggle_auto_clear() -> None:
        nonlocal auto_clear
        auto_clear = not auto_clear
        cfg.auto_clear = auto_clear
        save_config(cfg_path, cfg)

    def adjust_setting(delta: int) -> None:
        if launcher.settings_index == 0:
            cfg.trigger_source = (cfg.trigger_source + delta) % len(trigger_sources)
        elif launcher.settings_index == 1:
            cfg.midi_channel = max(1, min(16, cfg.midi_channel + delta))
            midi.channel = cfg.midi_channel
        elif 2 <= launcher.settings_index <= 6:
            idx = launcher.settings_index - 2
            cfg.knob_cc[idx] = max(-1, min(127, cfg.knob_cc[idx] + delta))
        elif launcher.settings_index == 7:
            palette_count = max(1, len(palette_names))
            api.fg_palette = (api.fg_palette + delta) % palette_count
        elif launcher.settings_index == 8:
            palette_count = max(1, len(palette_names))
            api.bg_palette = (api.bg_palette + delta) % palette_count
        elif launcher.settings_index == 9:
            toggle_auto_clear()
        cfg.fg_palette = api.fg_palette
        cfg.bg_palette = api.bg_palette
        cfg.auto_clear = auto_clear
        save_config(cfg_path, cfg)

    def save_preset(slot: int) -> None:
        if current_mode is None:
            return
        preset = Preset(
            knob_values=list(knobs),
            button_values=list(buttons),
            fg_palette=api.fg_palette,
            bg_palette=api.bg_palette,
            auto_clear=auto_clear,
        )
        presets.save_slot(current_mode.name, slot, preset)
        launcher.refresh_scenes()

    def step_scene(delta: int) -> None:
        nonlocal scene_index
        scene_index = ((scene_index - 1 + delta) % 8) + 1
        recall_preset(scene_index)

    in_launcher = True
    last_clock_counter = midi.state.clock_counter

    def handle_nk2_cc() -> None:
        nonlocal current_mode, module, auto_clear, in_launcher
        for cc in midi.state.cc_changed:
            value = midi.state.cc[cc]
            pressed = value > 0
            if in_launcher:
                if cc == NK2_FACTORY_MAP.transport["track_left"] and pressed:
                    launcher.set_tab(-1)
                    continue
                if cc == NK2_FACTORY_MAP.transport["track_right"] and pressed:
                    launcher.set_tab(1)
                    continue
                if cc == NK2_FACTORY_MAP.transport["rew"] and pressed:
                    if launcher.current_tab() == "Settings":
                        launcher.adjust_settings_index(-1, len(settings_items()))
                    elif launcher.current_tab() == "Modes":
                        launcher.mode_index = _wrap_index(launcher.mode_index, -1, len(modes.modes))
                    elif launcher.current_tab() == "Scenes":
                        launcher.scene_index = _wrap_index(launcher.scene_index, -1, len(launcher._scene_entries))
                    continue
                if cc == NK2_FACTORY_MAP.transport["ff"] and pressed:
                    if launcher.current_tab() == "Settings":
                        launcher.adjust_settings_index(1, len(settings_items()))
                    elif launcher.current_tab() == "Modes":
                        launcher.mode_index = _wrap_index(launcher.mode_index, 1, len(modes.modes))
                    elif launcher.current_tab() == "Scenes":
                        launcher.scene_index = _wrap_index(launcher.scene_index, 1, len(launcher._scene_entries))
                    continue
                if cc == NK2_FACTORY_MAP.transport["stop"] and pressed:
                    if launcher.current_tab() == "Settings":
                        adjust_setting(-1)
                    continue
                if cc == NK2_FACTORY_MAP.transport["play"] and pressed:
                    if launcher.current_tab() == "Settings":
                        adjust_setting(1)
                    else:
                        selected_mode = launcher.select_current_mode()
                        if launcher.current_tab() == "Modes" and selected_mode is not None:
                            current_mode = modes.set_index(selected_mode)
                            module = load_mode(current_mode)
                            in_launcher = False
                        elif launcher.current_tab() == "Scenes":
                            entry = launcher.select_current_scene()
                            recall_scene_entry(entry)
                            in_launcher = False
                    continue
                if cc == NK2_FACTORY_MAP.transport["marker_set"] and pressed:
                    overlay.toggle()
                    continue
                if cc == NK2_FACTORY_MAP.transport["marker_left"] and pressed:
                    toggle_auto_clear()
                    continue
                continue

            if cc in NK2_FACTORY_MAP.knobs:
                idx = NK2_FACTORY_MAP.knobs.index(cc)
                if idx < len(knobs):
                    knobs[idx] = value / 127.0
                continue
            if cc in NK2_FACTORY_MAP.sliders:
                idx = NK2_FACTORY_MAP.sliders.index(cc)
                if idx < len(knobs):
                    knobs[idx] = value / 127.0
                continue
            if cc in NK2_FACTORY_MAP.solo and pressed:
                slot = NK2_FACTORY_MAP.solo.index(cc) + 1
                recall_preset(slot)
                continue
            if cc in NK2_FACTORY_MAP.rec and pressed:
                slot = NK2_FACTORY_MAP.rec.index(cc) + 1
                save_preset(slot)
                continue
            if cc in NK2_FACTORY_MAP.mute and pressed:
                idx = NK2_FACTORY_MAP.mute.index(cc)
                if idx < len(buttons):
                    buttons[idx] = 1 - buttons[idx]
                continue

            if cc == NK2_FACTORY_MAP.transport["rew"] and pressed:
                current_mode = modes.prev()
                module = load_mode(current_mode)
                continue
            if cc == NK2_FACTORY_MAP.transport["ff"] and pressed:
                current_mode = modes.next()
                module = load_mode(current_mode)
                continue
            if cc == NK2_FACTORY_MAP.transport["stop"] and pressed:
                buttons[0] = 1 - buttons[0]
                continue
            if cc == NK2_FACTORY_MAP.transport["play"] and pressed:
                buttons[1] = 1 - buttons[1]
                continue
            if cc == NK2_FACTORY_MAP.transport["rec"] and pressed:
                buttons[2] = 1 - buttons[2]
                continue
            if cc == NK2_FACTORY_MAP.transport["cycle"] and pressed:
                buttons[3] = 1 - buttons[3]
                continue
            if cc == NK2_FACTORY_MAP.transport["track_left"] and pressed:
                step_scene(-1)
                continue
            if cc == NK2_FACTORY_MAP.transport["track_right"] and pressed:
                step_scene(1)
                continue
            if cc == NK2_FACTORY_MAP.transport["marker_set"] and pressed:
                overlay.toggle()
                continue
            if cc == NK2_FACTORY_MAP.transport["marker_left"] and pressed:
                toggle_auto_clear()
                continue

    def load_mode(mode):
        if mode is None:
            return
        api.set_mode_root(mode.path)
        module = modes.load_mode(mode)
        if module and hasattr(module, "setup"):
            try:
                module.setup(screen, api)
            except Exception:
                mode.error = traceback.format_exc()
        return module

    module = load_mode(current_mode)

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_TAB:
                    overlay.toggle()
                elif in_launcher:
                    if event.key == pygame.K_LEFTBRACKET:
                        launcher.set_tab(-1)
                    elif event.key == pygame.K_RIGHTBRACKET:
                        launcher.set_tab(1)
                    elif event.key == pygame.K_RETURN:
                        if launcher.current_tab() == "Modes":
                            selected = launcher.select_current_mode()
                            if selected is not None:
                                current_mode = modes.set_index(selected)
                                module = load_mode(current_mode)
                                in_launcher = False
                        elif launcher.current_tab() == "Scenes":
                            entry = launcher.select_current_scene()
                            recall_scene_entry(entry)
                            in_launcher = False
                    elif event.key == pygame.K_UP:
                        if launcher.current_tab() == "Settings":
                            launcher.adjust_settings_index(-1, len(settings_items()))
                        elif launcher.current_tab() == "Modes":
                            launcher.mode_index = _wrap_index(launcher.mode_index, -launcher._grid_cols, len(modes.modes))
                        elif launcher.current_tab() == "Scenes":
                            launcher.scene_index = _wrap_index(launcher.scene_index, -launcher._grid_cols, len(launcher._scene_entries))
                    elif event.key == pygame.K_DOWN:
                        if launcher.current_tab() == "Settings":
                            launcher.adjust_settings_index(1, len(settings_items()))
                        elif launcher.current_tab() == "Modes":
                            launcher.mode_index = _wrap_index(launcher.mode_index, launcher._grid_cols, len(modes.modes))
                        elif launcher.current_tab() == "Scenes":
                            launcher.scene_index = _wrap_index(launcher.scene_index, launcher._grid_cols, len(launcher._scene_entries))
                    elif event.key == pygame.K_LEFT:
                        if launcher.current_tab() == "Settings":
                            adjust_setting(-1)
                        elif launcher.current_tab() == "Modes":
                            launcher.mode_index = _wrap_index(launcher.mode_index, -1, len(modes.modes))
                        elif launcher.current_tab() == "Scenes":
                            launcher.scene_index = _wrap_index(launcher.scene_index, -1, len(launcher._scene_entries))
                    elif event.key == pygame.K_RIGHT:
                        if launcher.current_tab() == "Settings":
                            adjust_setting(1)
                        elif launcher.current_tab() == "Modes":
                            launcher.mode_index = _wrap_index(launcher.mode_index, 1, len(modes.modes))
                        elif launcher.current_tab() == "Scenes":
                            launcher.scene_index = _wrap_index(launcher.scene_index, 1, len(launcher._scene_entries))
                    elif event.key == pygame.K_p:
                        toggle_auto_clear()
                    elif event.key == pygame.K_F9:
                        devices = audio.available_input_devices()
                        device_selector.open([f"{i}: {name}" for i, name in devices])
                else:
                    if event.key == pygame.K_BACKSPACE:
                        in_launcher = True
                    elif event.key == pygame.K_LEFTBRACKET:
                        current_mode = modes.prev()
                        module = load_mode(current_mode)
                    elif event.key == pygame.K_RIGHTBRACKET:
                        current_mode = modes.next()
                        module = load_mode(current_mode)
                    elif event.key == pygame.K_p:
                        toggle_auto_clear()
                    elif event.key == pygame.K_z:
                        buttons[0] = 1 - buttons[0]
                    elif event.key == pygame.K_x:
                        buttons[1] = 1 - buttons[1]
                    elif event.key == pygame.K_c:
                        buttons[2] = 1 - buttons[2]
                    elif event.key == pygame.K_v:
                        buttons[3] = 1 - buttons[3]
                    elif event.key == pygame.K_1:
                        knob_index = 0
                    elif event.key == pygame.K_2:
                        knob_index = 1
                    elif event.key == pygame.K_3:
                        knob_index = 2
                    elif event.key == pygame.K_4:
                        knob_index = 3
                    elif event.key == pygame.K_5:
                        knob_index = 4
                    elif pygame.K_F1 <= event.key <= pygame.K_F8 and current_mode:
                        slot = event.key - pygame.K_F1 + 1
                        if pygame.key.get_mods() & pygame.KMOD_SHIFT:
                            save_preset(slot)
                        else:
                            recall_preset(slot)
                    elif event.key == pygame.K_F9:
                        devices = audio.available_input_devices()
                        device_selector.open([f"{i}: {name}" for i, name in devices])
                    elif event.key == pygame.K_UP:
                        if device_selector.active:
                            device_selector.move(-1)
                        else:
                            step = 0.02 if (pygame.key.get_mods() & pygame.KMOD_SHIFT) else 0.01
                            knobs[knob_index] = _clamp(knobs[knob_index] + step)
                    elif event.key == pygame.K_DOWN:
                        if device_selector.active:
                            device_selector.move(1)
                        else:
                            step = 0.02 if (pygame.key.get_mods() & pygame.KMOD_SHIFT) else 0.01
                            knobs[knob_index] = _clamp(knobs[knob_index] - step)
                    elif event.key == pygame.K_RETURN and device_selector.active:
                        devices = audio.available_input_devices()
                        if devices:
                            idx, _ = devices[device_selector.selected]
                            audio.stop()
                            audio.device = idx
                            audio.start()
                            cfg.audio_device = idx
                            save_config(cfg_path, cfg)
                        device_selector.close()
            elif event.type == pygame.KEYUP:
                pass

        if device_selector.active:
            device_selector.render(screen)
            pygame.display.flip()
            clock.tick(cfg.fps)
            continue

        midi.poll()

        if midi.state.last_program is not None and current_mode and not nk2_active:
            pc_map = presets.default_pc_map()
            slot = pc_map.get(midi.state.last_program)
            if slot:
                recall_preset(slot)
            midi.state.last_program = None

        if nk2_active:
            handle_nk2_cc()
        else:
            for cc in midi.state.cc_changed:
                if cc in cfg.knob_cc:
                    idx = cfg.knob_cc.index(cc)
                    if 0 <= idx < len(knobs):
                        knobs[idx] = midi.state.cc[cc] / 127.0

        knob_nav_moved = False
        if nk2_active:
            if abs(knobs[0] - last_nav_knobs[0]) > 0.01 or abs(knobs[1] - last_nav_knobs[1]) > 0.01:
                knob_nav_moved = True
                last_nav_knobs[0] = knobs[0]
                last_nav_knobs[1] = knobs[1]

        analysis = audio.analyze()
        api.audio_in = [int(v * 32768) for v in analysis.scope]
        api.audio_in_r = list(api.audio_in)
        api.audio_rms = analysis.rms
        api.audio_peak = analysis.peak
        api.audio_peak_r = analysis.peak
        api.fft = analysis.fft

        clock_tick = False
        if midi.state.clock_counter != last_clock_counter:
            last_clock_counter = midi.state.clock_counter
            clock_tick = True

        trig = False
        if cfg.trigger_source == 0:
            trig = analysis.trigger
        elif cfg.trigger_source == 1:
            trig = midi.state.note_new
        elif cfg.trigger_source == 2:
            trig = analysis.trigger or midi.state.note_new
        elif cfg.trigger_source == 3:
            trig = clock_tick and (midi.state.clock_counter % 6 == 0)
        elif cfg.trigger_source == 4:
            trig = clock_tick and (midi.state.clock_counter % 12 == 0)
        elif cfg.trigger_source == 5:
            trig = clock_tick and (midi.state.clock_counter % 24 == 0)
        elif cfg.trigger_source == 6:
            trig = clock_tick and (midi.state.clock_counter % 96 == 0)

        api.trig = trig
        api.audio_trig = trig

        api.midi_notes = midi.state.notes
        api.midi_note_new = midi.state.note_new
        api.midi_cc = midi.state.cc
        api.midi_clock = midi.state.clock

        if not nk2_active:
            # CC mapping to knobs (defaults to 20-24)
            for i, cc in enumerate(cfg.knob_cc[:5]):
                if 0 <= cc < 128:
                    val = midi.state.cc[cc] / 127.0
                    if val > 0:
                        knobs[i] = val

        api.knob_values = knobs
        api.button_values = buttons

        if in_launcher:
            if nk2_active and knob_nav_moved:
                if launcher.current_tab() == "Modes":
                    launcher.set_mode_index_from_knobs(knobs[0], knobs[1])
                elif launcher.current_tab() == "Scenes":
                    launcher.set_scene_index_from_knobs(knobs[0], knobs[1])
                elif launcher.current_tab() == "Settings":
                    launcher.set_settings_index_from_knob(knobs[1], len(settings_items()))

            launcher.draw(screen, settings_items())
            overlay.draw(
                screen,
                "Launcher",
                clock.get_fps(),
                analysis.rms,
                knobs,
                buttons,
                midi.state.activity,
                audio.error,
                midi.error,
                auto_clear,
            )
            pygame.display.flip()
            clock.tick(cfg.fps)
            continue

        api.color_picker_bg(api.knob5)
        api.auto_clear = auto_clear
        if auto_clear:
            screen.fill(api.bg_color)

        if module and hasattr(module, "draw"):
            try:
                module.draw(screen, api)
            except Exception:
                current_mode.error = traceback.format_exc()

        overlay.draw(
            screen,
            current_mode.name if current_mode else "(none)",
            clock.get_fps(),
            analysis.rms,
            knobs,
            buttons,
            midi.state.activity,
            audio.error,
            midi.error,
            auto_clear,
        )

        pygame.display.flip()
        clock.tick(cfg.fps)

    audio.stop()
    midi.stop()
    pygame.quit()
    return 0
