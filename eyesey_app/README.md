# Eyesey Desktop Runtime

A local, offline desktop runtime for EYESY OS v3-style Python/pygame modes. This uses the modes already in this repo and exposes a compatibility API (knobs, audio scope, trigger, palettes).

## Quick Start
1. Create a venv (Python 3.11+):

```bash
cd /Users/augie/Projects/eyesy-dsk/eyesey_app
python3 -m venv .venv
source .venv/bin/activate
```

2. Install dependencies (see confirmation note below):

```bash
pip install -r requirements.txt
```

3. Run from source:

```bash
python -m eyesey --modes ../EYESY_Modes_Pygame-master
```

If you omit `--modes`, it defaults to `../EYESY_Modes_Pygame-master` (or `../EYESY_Modes_OSv3-main` if the pygame set is missing).

## Controls
### Launcher (startup screen)
- `[` / `]`: Switch tabs (Modes / Scenes / Settings)
- Arrow keys: Navigate grid or settings
- `Enter`: Launch selected mode/scene
- `P`: Toggle Auto Clear (Persist)
- `F9`: Audio input device picker
- `Tab`: Toggle overlay
- `Esc`: Quit

### In-Mode
- `Backspace`: Return to Launcher
- `[` / `]`: Previous / Next mode
- `P`: Toggle Auto Clear (Persist mode)
- `1`-`4`: Select knob 1-4
- `5`: Select knob 5 (background)
- `Up` / `Down`: Adjust selected knob (hold Shift for faster)
- `Z` `X` `C` `V`: Toggle buttons 1-4
- `F1`-`F8`: Recall preset slot 1-8
- `Shift` + `F1`-`F8`: Save preset slot 1-8
- `F9`: Audio input device picker
- `Tab`: Toggle overlay
- `Esc`: Quit

## nanoKONTROL2 (Factory CC Map)
If a `nanoKONTROL2` input is detected, the app switches to a native mapping.

### Launcher
- Track Left/Right -> Switch tabs (Modes / Scenes / Settings)
- Play -> Launch selected mode/scene or increment setting
- Stop -> Decrement setting (Settings tab)
- Rew/Fwd -> Move selection up/down in Settings tab
- Marker Set -> Toggle overlay
- Marker Left -> Toggle Auto Clear (Persist)

### In-Mode
- Knobs 1-5 -> Eyesey knobs 1-5
- Sliders 1-5 -> Eyesey knobs 1-5 (duplicate for larger throw)
- Solo 1-8 -> Recall preset slots 1-8
- Rec 1-8 -> Save preset slots 1-8
- Mute 1-4 -> Toggle buttons 1-4
- Transport Rew/Fwd -> Prev/Next mode
- Transport Stop/Play/Rec/Cycle -> Buttons 1-4
- Track Left/Right -> Previous/Next preset slot
- Marker Set -> Toggle overlay
- Marker Left -> Toggle Auto Clear (Persist)

## Presets (Scenes)
Presets are stored per mode as JSON at:
`~/.eyesey/scenes/<Mode Name>/scene-01.json` ... `scene-08.json`

MIDI Program Change 0-7 maps to slots 1-8 by default.

## Build (macOS .app)
One-command build with PyInstaller (includes app icon):

```bash
pyinstaller --noconfirm --windowed --name Eyesey \
  --icon assets/eyesey.icns \
  --add-data "../EYESY_Modes_Pygame-master:EYESY_Modes_Pygame-master" \
  eyesey/__main__.py
```

## Build (Windows .exe)
One-command build with PyInstaller:

```bat
pyinstaller --noconfirm --onefile --windowed --name Eyesey ^
  --add-data "..\EYESY_Modes_Pygame-master;EYESY_Modes_Pygame-master" ^
  eyesey\__main__.py
```

If you want to bundle a different modes folder, swap the `--add-data` path.

## How To Add A Mode
1. Create a new folder under your modes directory (for example `../EYESY_Modes_Pygame-master/My Mode`).
2. Add a `main.py` with `setup(screen, eyesy)` and `draw(screen, eyesy)`.
3. Add assets under that mode folder (e.g. `Images/`, `Fonts/`).
4. Restart the app; it will scan the modes directory on launch.

## Auto-launch on macOS (LaunchAgent)
One-click install:

```bash
./install_launchagent.sh
```

Disable/remove:

```bash
./uninstall_launchagent.sh
```

Logs:
- `~/.eyesey/logs/eyesey.out.log`
- `~/.eyesey/logs/eyesey.err.log`
