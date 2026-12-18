#!/usr/bin/env python3
"""
VIM-CRAWLER: The Terminal Dungeon Adventure
A retro dungeon crawler RPG built to teach Vim motions, operators, and modality.
"""

import argparse
import curses
import sys

from game.engine import GameEngine
from game.levels import DIFFICULTIES
from game.parser import VimParser, ActionType, Mode
from game.ui import CursesUI


def parse_args():
    parser = argparse.ArgumentParser(description="VIM-CRAWLER: A classic CLI adventure to teach Vim.")
    parser.add_argument("--level", "-l", type=int, default=None, help="Start directly at level 1-9.")
    parser.add_argument(
        "--difficulty",
        "-d",
        choices=list(DIFFICULTIES),
        default="easy",
        help="Difficulty level: easy, medium, or hard (default: easy).",
    )
    parser.add_argument(
        "--timed",
        "-t",
        action="store_true",
        help="Enable Timed Mode (beat each chamber before time runs out or start over).",
    )
    parser.add_argument("--load", action="store_true", help="Resume from savegame.json.")
    parser.add_argument("--no-intro", action="store_true", help="Skip the retro ASCII title screen.")
    return parser.parse_args()


def game_loop(stdscr, args):
    ui = CursesUI(stdscr)
    engine = GameEngine(difficulty=args.difficulty, timed_mode=args.timed)
    parser = VimParser()

    # Load save if requested
    if args.load:
        engine.load_game()
    elif args.level is not None:
        level_idx = max(0, min(8, args.level - 1))
        engine.load_level(level_idx)

    # Show title screen unless skipped
    if not args.no_intro:
        start_game = ui.draw_title_screen(engine)
        if not start_game:
            return

    # Start the level timer fresh as gameplay begins, and enable live ticking in timed mode
    engine.reset_level_timer()
    stdscr.timeout(200 if engine.timed_mode else -1)

    # Main interactive game loop
    running = True
    while running:
        engine.check_timer()
        ui.draw(engine, parser)

        try:
            key = stdscr.getch()
        except KeyboardInterrupt:
            # Handle Ctrl+C like Vim (cancels or warns)
            parser.reset_pending()
            parser.mode = Mode.NORMAL
            engine.add_message("Type ':q' to exit the dungeon.", "warn")
            continue

        # Poll timeout tick in Timed Mode (no key pressed)
        if key == -1:
            continue

        # Terminal resize event
        if key == curses.KEY_RESIZE:
            try:
                curses.update_lines_cols()
            except Exception:
                pass
            continue

        # Handle Time's Up defeat overlay
        if engine.time_expired:
            if key in (ord("r"), ord("R"), 10, 13):
                parser.reset_pending()
                parser.input_buffer = ""
                parser.mode = Mode.NORMAL
                engine.retry_current_level()
            elif key in (ord("n"), ord("N")):
                parser.reset_pending()
                parser.input_buffer = ""
                parser.mode = Mode.NORMAL
                engine.restart_game()
            elif key in (ord("q"), ord("Q"), 27):
                running = False
            continue

        # Dismiss help modal with Esc or 'q'
        if engine.show_help_modal:
            if key in (27, ord("q"), ord("Q")):
                engine.set_help_modal(False)
                continue

        # Process keystroke through the Vim parser
        action = parser.process_key(key)

        # Execute action in engine
        keep_going = engine.execute_action(action, parser.mode)
        if not keep_going:
            running = False


def main():
    args = parse_args()
    try:
        curses.wrapper(lambda stdscr: game_loop(stdscr, args))
    except Exception as e:
        print(f"\n[VIM-CRAWLER] Game terminated: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
