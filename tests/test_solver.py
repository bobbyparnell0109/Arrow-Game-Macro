"""Unit tests for the puzzle solver and board parsing."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from arrow_macro.solver import Board, Direction, Tile, solve  # noqa: E402


def _check_solution_valid(board: Board, solution):
    """Replay the solution and assert every tap was legal and the board clears."""
    tiles = dict(board.tiles)
    for pos in solution.order:
        assert pos in tiles, f"tapped {pos} but no tile there"
        assert board.is_removable(pos, tiles), f"illegal tap at {pos}"
        del tiles[pos]
    assert not tiles, f"board not cleared, remaining: {tiles}"


def test_single_tile_points_off_board():
    board = Board.from_text("R")
    sol = solve(board)
    assert sol.solved
    assert sol.order == [(0, 0)]


def test_direction_parsing_aliases():
    assert Direction.from_str("u") == Direction.UP
    assert Direction.from_str(">") == Direction.RIGHT
    assert Direction.from_str("LEFT") == Direction.LEFT
    assert Direction.from_str("v") == Direction.DOWN


def test_blocker_must_go_first():
    # Left tile points right (blocked by the right tile); right tile points
    # right and is free. Right one must be removed first.
    board = Board.from_text("R R")
    sol = solve(board)
    assert sol.solved
    assert sol.order == [(0, 1), (0, 0)]
    _check_solution_valid(board, sol)


def test_mutual_block_is_unsolvable():
    # > <  : each points into the other; nothing is removable.
    board = Board.from_text("> <")
    sol = solve(board)
    assert not sol.solved
    assert len(sol.remaining) == 2


def test_column_dependency():
    # Down arrows stacked vertically: the bottom one must leave first.
    board = Board.from_text("v\nv\nv")
    sol = solve(board)
    assert sol.solved
    assert sol.order == [(2, 0), (1, 0), (0, 0)]
    _check_solution_valid(board, sol)


def test_mixed_board_solvable():
    # Column 2 is a stack of down-arrows that must clear bottom-up; the two
    # right-arrows in row 1 can only escape once that column is gone, so this
    # exercises a cross-row/column dependency rather than independent tiles.
    board = Board.from_text(
        ". . v\n"
        "> > v\n"
        ". . v"
    )
    sol = solve(board)
    _check_solution_valid(board, sol)
    assert sol.solved
    # column must clear bottom-up before the row's right-arrows can leave
    assert sol.order.index((2, 2)) < sol.order.index((1, 2))
    assert sol.order.index((1, 2)) < sol.order.index((1, 1))


def test_stacked_tile_expands_taps():
    board = Board.from_grid([["R3"]])
    sol = solve(board)
    assert sol.solved
    assert sol.order == [(0, 0)]
    assert sol.taps == [(0, 0), (0, 0), (0, 0)]


def test_empty_board():
    board = Board.from_text(". .\n. .")
    sol = solve(board)
    assert sol.solved
    assert sol.taps == []


def test_arrow_pointing_into_wall_with_blockers_behind():
    # Left arrow at column 0 already at the edge -> immediately removable.
    board = Board.from_text("< R")
    sol = solve(board)
    assert sol.solved
    # The left arrow at (0,0) escapes left; the R at (0,1) escapes right.
    _check_solution_valid(board, sol)


def test_large_chain_solvable():
    # A row of right-pointing arrows: must clear right-to-left.
    n = 8
    board = Board.from_text(" ".join(["R"] * n))
    sol = solve(board)
    assert sol.solved
    assert sol.order == [(0, c) for c in range(n - 1, -1, -1)]
    _check_solution_valid(board, sol)


if __name__ == "__main__":
    import traceback

    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    failed = 0
    for t in tests:
        try:
            t()
            print(f"PASS {t.__name__}")
        except Exception:
            failed += 1
            print(f"FAIL {t.__name__}")
            traceback.print_exc()
    print(f"\n{len(tests) - failed}/{len(tests)} passed")
    raise SystemExit(1 if failed else 0)
