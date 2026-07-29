# EYESY OS v3 Manual (NK2 Control Mapping Edition)

This is a condensed, practical manual keyed to the controls you actually have: a **Korg nanoKONTROL2 (factory CC map)**. It follows the EYESY OS v3 manual sections and fills in NK2 equivalents where the manual calls out front‑panel controls. Source manual: Critter & Guitari EYESY OS v3.

## 1) Core Concepts (Modes, Scenes)
- **Modes** are the visual “patches.” You step through them using the Mode Selector buttons on EYESY.
- **Scenes** are snapshots of the current mode state, including knob values and the Persist Toggle state.

### NK2 equivalents
- **Mode Select (back/forward)** → NK2 **Transport Rew / Fwd**
- **Scene Select (back/forward)** → NK2 **Track Left / Track Right**
- **Scene Save** → NK2 **Rec 1–8** (saves to that slot)
- **Scene Recall** → NK2 **Solo 1–8** (recalls that slot)

## 2) Mode Parameter Controls (Knobs)
The OS v3 manual treats the **five knobs** as mode parameters (plus palette behavior). They’re absolute controls — turning a knob immediately updates the parameter.

### NK2 equivalents
- **Knob 1–5** → NK2 **Knobs 1–5** (primary)
- **Knob 1–5** → NK2 **Sliders 1–5** (duplicate mapping with larger throw)

## 3) Functional Controls (Bottom Row)
The OS v3 manual’s bottom row includes Mode Select, Scene Select, Scene Save, Screenshot, Trigger, On‑Screen Display, Persist Toggle, etc.

### Launcher / On‑Screen Menu (Desktop)
The desktop runtime starts in a Launcher screen with tabs for **Modes**, **Scenes**, and **Settings**. This mimics the OS menu behavior and exposes palette selection and MIDI settings without needing the hardware buttons.

### NK2 equivalents
- **Mode Select (back/forward)** → NK2 **Transport Rew / Fwd**
- **Scene Select (back/forward)** → NK2 **Track Left / Track Right**
- **Scene Save** → NK2 **Rec 1–8** (save to that slot)
- **Scene Recall** → NK2 **Solo 1–8** (recall that slot)
- **Persist Toggle** (aka “don’t clear the screen each frame”) → NK2 **Marker Left**
- **On‑Screen Display (OSD) toggle** → NK2 **Marker Set**

### Not currently mapped
- **Screenshot** button (manual: saves a grab to Grabs folder) — not mapped yet
- **Trigger** button (manual: used for testing or forcing a trigger) — not mapped yet
- **Shift + shortcuts / Knob Sequencer** — not implemented yet in this desktop runtime

(We can map these easily if you want.)

## 4) Persist Toggle (Trails Mode)
The manual explains that each mode draws a frame, and normally the screen is cleared first. **Persist Toggle disables this clearing**, so new frames draw on top of old ones for trails and feedback.

### NK2 equivalent
- **Persist Toggle** → NK2 **Marker Left**

## 5) Scenes & MIDI Program Change
OS v3 supports mapping MIDI Program Change numbers to scenes.

### NK2 equivalent
- **Program Change scene mapping** is not used by the NK2 mapping. Instead:
  - **Solo 1–8** recalls scenes 1–8
  - **Rec 1–8** saves scenes 1–8

(If you want PC mapping in addition, I can add it.)

## 6) File Structure
OS v3 organizes around **Modes, Scenes, Grabs, System** folders.

### Desktop runtime equivalents
- **Modes** → the folder you point to with `--modes`
- **Scenes** → `~/.eyesey/scenes/<Mode Name>/scene-0X.json`
- **Grabs** → not implemented yet (can be added)
- **System** → `~/.eyesey/config.json` and palette settings

## 7) Palettes (Foreground / Background)
The OS v3 manual exposes separate **Foreground** and **Background** palettes. In the desktop runtime, both are adjustable in the **Settings** tab.

### NK2 equivalents (Settings tab)
- **Play**: increment selected setting
- **Stop**: decrement selected setting
- **Rew/Fwd**: move up/down in the settings list

## 8) Programming & API (Quick Reference)
The manual’s API section describes the `eyesy` object used by modes (audio buffers, knobs, etc.).

### Runtime compatibility coverage
- `eyesy.audio_in`, `eyesy.audio_in_r` → 100‑sample audio buffers
- `eyesy.knob1..knob5` → 0..1 knob values
- `eyesy.trig` / `eyesy.audio_trig` → audio threshold trigger
- `eyesy.color_picker*` → palette helpers

## 8) EYESY Editor (from the manual)
The official editor is **web‑based** and runs on the EYESY itself (browse to its IP). It allows file management and editing of modes live.

### Desktop runtime note
We don’t currently expose a web editor in this app. See the next section for what’s possible.
