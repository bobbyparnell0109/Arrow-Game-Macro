# Arrow-Game-Macro

An auto-player for **[Arrows – Puzzle Escape](https://apps.apple.com/app/id1583251612)**
(Lessmore GmbH) — the logic game where you tap arrow tiles to fly them off the
board and must clear every tile by removing blockers in the right order.

The macro does three things:

1. **Sees** the board — reads a screenshot into a grid of arrow directions.
2. **Solves** it — computes a tap sequence that clears the level.
3. **Plays** it — taps the device for you, level after level, hands-free.

The solver and board reader are platform-independent. The only platform-specific
piece is the *backend* that captures the screen and sends taps, so the same
brain drives Android, a Mac-mirrored iPhone, or a "tell me where to tap" manual
mode.

---

## How the puzzle is solved

Each arrow leaves the board only if every cell between it and the edge (in the
direction it points) is empty. Removing a tile can only *empty* cells, so it can
only ever **unblock** other tiles — never block one that was clear. That makes
"removable" monotonic: repeatedly removing every currently-unblocked arrow
clears any solvable level, and if you ever get stuck with tiles left, the level
is genuinely impossible (e.g. `>` and `<` pointing into each other). The solver
(`arrow_macro/solver.py`) is this greedy pass, and it's provably correct and
complete for the model. It's covered by `tests/test_solver.py` (10 tests).

---

## Quick start (no device — try the brain)

The solver runs on a board typed as text. `^ v < >` (or `U D L R`) are arrows,
`.` is empty:

```bash
python run.py solve --text "R R R . > > v
                            .  .  . .  . . v
                            .  .  . .  . . v"
```

It prints the board and the exact tap order. Run the tests with:

```bash
python tests/test_solver.py
```

---

## Playing on a real device

You need three things: a **backend**, a **calibration** (where the grid is on
screen), and **arrow templates** (what each direction looks like).

### 1. Pick a backend

| Backend        | Target                                   | Needs                                  |
|----------------|------------------------------------------|----------------------------------------|
| `android`      | Android phone or emulator (BlueStacks, Google Play Games, AVD) running the Android build | `adb` on PATH; `adb devices` authorised |
| `macos_mirror` | A real **iPhone** mirrored to a Mac via **iPhone Mirroring** (macOS 15+) | `cliclick` (`brew install cliclick`); Screen Recording + Accessibility permission |
| `manual`       | Anything — prints the taps, you perform them | nothing                                |

> **iOS note:** Apple does not allow software to tap App Store games on a
> non-jailbroken iPhone directly. The supported, no-jailbreak route is
> **iPhone Mirroring** on a Mac: the bot screenshots the mirror window and
> clicks it, and those clicks are forwarded to the phone as taps. If you don't
> have a Mac, use the Android build with the `android` backend, or `manual`
> mode on any device.

### 2. Install vision deps

```bash
pip install -r requirements.txt   # opencv-python + numpy (for screenshot reading)
```

### 3. Calibrate the grid

Take one screenshot of a level. Measure the board's bounding box in pixels
(top-left corner `X Y`, width `W`, height `H`) and the grid size, then:

```bash
python run.py calibrate --image shot.png --rows 6 --cols 6 --box 40 320 700 700 --out calib.json
```

This writes `calib.json` with the cell pitch so the bot can map any `(row, col)`
to a pixel to tap.

### 4. Make arrow templates

Crop one clean example of each arrow from a screenshot and save them into
`templates/` as `up.png`, `down.png`, `left.png`, `right.png`. Template matching
is the most reliable detector. (If templates are missing, a geometric heuristic
is used as a best-effort fallback.)

Verify the reader before playing:

```bash
python run.py solve --image shot.png --calib calib.json --templates templates
```

The printed board should match what's on screen. Adjust the box/grid if not.

### 5. Play

```bash
# Android device/emulator, up to 30 levels:
python run.py play --backend android --calib calib.json --templates templates --levels 30

# Mac-mirrored iPhone:
python run.py play --backend macos_mirror --calib calib.json --templates templates --levels 30

# Dry run on a saved screenshot (taps nothing, prints what it would do):
python run.py play --backend manual --screenshot shot.png --calib calib.json --templates templates
```

If a level needs a tap to advance (a "Next" button), set `next_button: [x, y]`
in `calib.json` and the bot will press it between levels. Tune `tap_delay` and
`level_delay` there too if the game animates between moves.

---

## Project layout

```
arrow_macro/
  solver.py          # puzzle model + greedy solver (pure logic, tested)
  vision.py          # screenshot -> Board (template match + heuristic)
  config.py          # Calibration: grid <-> pixel mapping, timing, save/load
  bot.py             # capture -> read -> solve -> tap -> next-level loop
  backends/
    base.py          # Backend interface (capture + tap)
    android.py       # ADB screencap / input tap
    macos_mirror.py  # screencapture + cliclick for iPhone Mirroring
    manual.py        # dry-run / "tap here yourself"
run.py               # CLI: solve | play | calibrate
tests/test_solver.py # solver unit tests
templates/           # your up/down/left/right crops go here
```

## Limitations & notes

- **Vision needs your tuning.** Grid box and arrow templates are device- and
  art-specific; budget a few minutes calibrating. The solver itself needs none.
- **Game-model assumption.** The solver assumes "an arrow escapes when its path
  to the edge is clear." If a level introduces a new mechanic (ice, walls,
  rotating tiles), extend `solver.py` — the search structure is in one place.
- This automates a single-player, offline puzzle game for your own convenience.
