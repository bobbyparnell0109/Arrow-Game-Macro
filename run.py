#!/usr/bin/env python3
"""Command-line entrypoint for the Arrows auto-player.

Examples
--------
Solve a board typed as text (no device needed -- great for trying the solver)::

    python run.py solve --text "R . L
                                D ^ <
                                > . U"

Solve from a screenshot using a calibration file::

    python run.py solve --image shot.png --calib calib.json --templates templates

Auto-play levels on an Android device/emulator::

    python run.py play --backend android --calib calib.json --templates templates --levels 30

Dry-run the whole pipeline on a saved screenshot (prints taps, taps nothing)::

    python run.py play --backend manual --screenshot shot.png --calib calib.json

Build a calibration interactively from one screenshot::

    python run.py calibrate --image shot.png --rows 6 --cols 6 --out calib.json
"""

from __future__ import annotations

import argparse
import sys

from arrow_macro.config import Calibration
from arrow_macro.solver import Board, solve


def cmd_solve(args: argparse.Namespace) -> int:
    if args.text:
        board = Board.from_text(args.text)
    elif args.image:
        if not args.calib:
            print("--image requires --calib (grid geometry).", file=sys.stderr)
            return 2
        from arrow_macro import vision
        calib = Calibration.load(args.calib)
        board = vision.detect_board(args.image, calib, args.templates)
    else:
        print("Provide --text or --image.", file=sys.stderr)
        return 2

    print("Board:")
    print(board.render())
    solution = solve(board)
    print()
    if solution.solved:
        print(f"SOLVED in {len(solution.order)} moves "
              f"({len(solution.taps)} taps).")
        print("Tap order (row, col):")
        for i, pos in enumerate(solution.order, 1):
            print(f"  {i:>3}. {pos}")
    else:
        print(f"UNSOLVABLE under this model: {len(solution.remaining)} tile(s) "
              "remain with no clear path (e.g. arrows blocking each other).")
        print(board.render(solution.remaining))
    return 0 if solution.solved else 1


def cmd_play(args: argparse.Namespace) -> int:
    from arrow_macro.backends import get_backend
    from arrow_macro.bot import Bot

    calib = Calibration.load(args.calib)
    kwargs = {}
    if args.backend == "manual":
        kwargs["screenshot"] = args.screenshot
    if args.serial:
        kwargs["serial"] = args.serial
    backend = get_backend(args.backend, **kwargs)

    bot = Bot(backend, calib, templates_dir=args.templates)
    result = bot.play(max_levels=args.levels)
    print(f"\nDone: solved {result.levels_solved}/{result.levels_played} levels.")
    return 0


def cmd_calibrate(args: argparse.Namespace) -> int:
    """Build a calibration from a screenshot.

    Provide the board's bounding box (--box X Y W H) measured in the screenshot,
    plus rows/cols; the cell pitch is derived. If --box is omitted the whole
    image is assumed to be the board.
    """
    from arrow_macro import vision
    img = vision.load_image(args.image)
    h, w = img.shape[:2]
    if args.box:
        x, y, bw, bh = args.box
    else:
        x, y, bw, bh = 0, 0, w, h

    calib = Calibration(
        rows=args.rows,
        cols=args.cols,
        origin_x=x,
        origin_y=y,
        cell_w=bw / args.cols,
        cell_h=bh / args.rows,
        board_box=(x, y, bw, bh),
    )
    calib.save(args.out)
    print(f"Wrote calibration to {args.out}:")
    print(f"  grid {args.rows}x{args.cols}, board box ({x},{y},{bw},{bh})")
    print(f"  cell size {calib.cell_w:.1f}x{calib.cell_h:.1f}px")
    print("\nNext: crop one arrow per direction into the templates dir as "
          "up.png/down.png/left.png/right.png, then test with:")
    print(f"  python run.py solve --image {args.image} --calib {args.out} "
          "--templates templates")
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Arrows - Puzzle Escape auto-player")
    sub = p.add_subparsers(dest="cmd", required=True)

    ps = sub.add_parser("solve", help="solve a board from text or a screenshot")
    ps.add_argument("--text", help="board as whitespace-separated rows")
    ps.add_argument("--image", help="screenshot path")
    ps.add_argument("--calib", help="calibration JSON (required with --image)")
    ps.add_argument("--templates", help="templates dir for arrow detection")
    ps.set_defaults(func=cmd_solve)

    pp = sub.add_parser("play", help="auto-play levels on a device")
    pp.add_argument("--backend", required=True,
                    choices=["android", "macos_mirror", "manual"])
    pp.add_argument("--calib", required=True, help="calibration JSON")
    pp.add_argument("--templates", help="templates dir for arrow detection")
    pp.add_argument("--levels", type=int, default=50, help="max levels to play")
    pp.add_argument("--screenshot", help="screenshot path (manual backend)")
    pp.add_argument("--serial", help="adb device serial (android backend)")
    pp.set_defaults(func=cmd_play)

    pc = sub.add_parser("calibrate", help="build a calibration from a screenshot")
    pc.add_argument("--image", required=True)
    pc.add_argument("--rows", type=int, required=True)
    pc.add_argument("--cols", type=int, required=True)
    pc.add_argument("--box", type=int, nargs=4, metavar=("X", "Y", "W", "H"),
                    help="board bounding box in the screenshot")
    pc.add_argument("--out", default="calib.json")
    pc.set_defaults(func=cmd_calibrate)

    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
