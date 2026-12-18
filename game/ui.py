"""
Curses User Interface for VIM-CRAWLER.
Renders dungeon viewport, side panel with quest codex, status bar,
command buffer, narrative message log, modals, and retro ASCII art.
"""

import curses
import random
import textwrap
from typing import Tuple, List, Optional
from game.engine import GameEngine
from game.levels import DIFFICULTIES
from game.parser import Mode, VimParser


# Randomized ASCII title screen banners (every banner has uniform row widths <= 78 cols)
TITLE_BANNERS: List[List[str]] = [
    # 1. Classic Slant ASCII (5x68)
    [
        r" _    ________  ___     __________  ___ _       ____    __________  ",
        r"| |  / /  _/  |/  /    / ____/ __ \/   | |     / / /   / ____/ __ \ ",
        r"| | / // // /|_/ /____/ /   / /_/ / /| | | /| / / /   / __/ / /_/ / ",
        r"| |/ // // /  / /____/ /___/ _, _/ ___ | |/ |/ / /___/ /___/ _, _/  ",
        r"|___/___/_/  /_/     \____/_/ |_/_/  |_|__/|__/_____/_____/_/ |_|   ",
    ],
    # 2. ANSI 3D Shadow (6x77)
    [
        "██╗  ██╗██╗███╗  ███╗     █████╗█████╗  ████╗ ██╗    ██╗██╗    ██████╗█████╗ ",
        "██║  ██║██║████╗████║    ██╔═══╝██╔═██╗██╔═██╗██║    ██║██║    ██╔═══╝██╔═██╗",
        "██║  ██║██║██╔███╔██║███╗██║    █████╔╝██████║██║ ██╗██║██║    █████╗ █████╔╝",
        "╚██╗██╔╝██║██║╚█╔╝██║╚══╝██║    ██╔═██╗██╔═██║██║██████║██║    ██╔══╝ ██╔═██╗",
        " ╚███╔╝ ██║██║ ╚╝ ██║    ╚█████╗██║ ██║██║ ██║╚███╔███╔╝██████╗██████╗██║ ██║",
        "  ╚══╝  ╚═╝╚═╝    ╚═╝     ╚════╝╚═╝ ╚═╝╚═╝ ╚═╝ ╚══╝╚══╝ ╚═════╝╚═════╝╚═╝ ╚═╝",
    ],
    # 3. Solid Retro Pixel Block (5x61)
    [
        "█   █ ███ █   █      ███  ████   ███  █   █ █     █████ ████ ",
        "█   █  █  ██ ██     █   █ █   █ █   █ █   █ █     █     █   █",
        "█   █  █  █ █ █ ███ █     ████  █████ █ █ █ █     ████  ████ ",
        " █ █   █  █   █     █   █ █  █  █   █ ██ ██ █     █     █  █ ",
        "  █   ███ █   █      ███  █   █ █   █ █   █ █████ █████ █   █",
    ],
    # 4. Ornate Temple Runes Plaque (5x48)
    [
        "╔══════════════════════════════════════════════╗",
        "║  ╦  ╦ ╦ ╔╦╗     ╔═╗ ╦═╗ ╔═╗ ╦ ╦ ╦   ╔═╗ ╦═╗  ║",
        "║  ╚╗╔╝ ║ ║║║ ═══ ║   ╠╦╝ ╠═╣ ║║║ ║   ╠╣  ╠╦╝  ║",
        "║   ╚╝  ╩ ╩ ╩     ╚═╝ ╩╚═ ╩ ╩ ╚╩╝ ╩═╝ ╚═╝ ╩╚═  ║",
        "╚══════════════════════════════════════════════╝",
    ],
    # 5. Classic Pure-ASCII Figlet (4x73)
    [
        "__   __ _  __  __       ____  ____    ___  __      __ _      ____  ____  ",
        "\\ \\ / /| ||  \\/  | ___ / ___||  _ \\  / _ \\ \\ \\ /\\ / /| |    | ___||  _ \\ ",
        " \\ V / | || |\\/| ||___|| |___| |_) |/ ___ \\ \\ V  V / | |___ |  _| | |_) |",
        "  \\_/  |_||_|  |_|     \\____||_| \\_\\/_/ \\_\\  \\_/\\_/  |_____||____||_| \\_\\",
    ],
]


def get_random_title_banner() -> List[str]:
    """Return a randomly selected ASCII title banner."""
    return random.choice(TITLE_BANNERS)


# Color pair identifiers
CP_DEFAULT = 1
CP_PLAYER = 2
CP_WALL = 3
CP_FLOOR = 4
CP_STAIRS = 5
CP_ITEM = 6
CP_ENEMY = 7
CP_DOOR = 8
CP_SEARCH = 9
CP_STATUS = 10
CP_ALERT = 11
CP_SUCCESS = 12
CP_INFO = 13
CP_BORDER = 14
CP_TITLE = 15


class CursesUI:
    def __init__(self, stdscr):
        self.stdscr = stdscr
        self._init_colors()
        try:
            curses.curs_set(0)  # Hide real cursor; we render @ as the Vim cursor
        except Exception:
            pass
        try:
            self.stdscr.nodelay(False)
            self.stdscr.keypad(True)
        except Exception:
            pass

    def _init_colors(self):
        try:
            if curses.has_colors():
                curses.start_color()
                try:
                    curses.use_default_colors()
                except Exception:
                    pass

                # Initialize color pairs
                curses.init_pair(CP_DEFAULT, curses.COLOR_WHITE, -1)
                curses.init_pair(CP_PLAYER, curses.COLOR_YELLOW, curses.COLOR_BLUE)  # Inverted bold yellow
                curses.init_pair(CP_WALL, curses.COLOR_BLUE, -1)
                curses.init_pair(CP_FLOOR, curses.COLOR_WHITE, -1)
                curses.init_pair(CP_STAIRS, curses.COLOR_CYAN, -1)
                curses.init_pair(CP_ITEM, curses.COLOR_YELLOW, -1)
                curses.init_pair(CP_ENEMY, curses.COLOR_RED, -1)
                curses.init_pair(CP_DOOR, curses.COLOR_MAGENTA, -1)
                curses.init_pair(CP_SEARCH, curses.COLOR_BLACK, curses.COLOR_YELLOW)
                curses.init_pair(CP_STATUS, curses.COLOR_BLACK, curses.COLOR_WHITE)
                curses.init_pair(CP_ALERT, curses.COLOR_RED, -1)
                curses.init_pair(CP_SUCCESS, curses.COLOR_GREEN, -1)
                curses.init_pair(CP_INFO, curses.COLOR_CYAN, -1)
                curses.init_pair(CP_BORDER, curses.COLOR_CYAN, -1)
                curses.init_pair(CP_TITLE, curses.COLOR_MAGENTA, -1)
        except Exception:
            pass

    def draw(self, engine: GameEngine, parser: VimParser):
        self.stdscr.erase()
        max_y, max_x = self.stdscr.getmaxyx()

        # Check minimum terminal dimensions (80x24)
        if max_y < 24 or max_x < 80:
            msg = f"Terminal too small ({max_x}x{max_y}). Please resize to at least 80x24."
            try:
                self.stdscr.addstr(max_y // 2, max(0, (max_x - len(msg)) // 2), msg, curses.color_pair(CP_ALERT))
            except curses.error:
                pass
            self.stdscr.refresh()
            return

        # Modal overlays take precedence if active
        if engine.show_help_modal:
            self._draw_help_modal(max_y, max_x)
            self.stdscr.refresh()
            return

        if engine.time_expired:
            self._draw_timeout_screen(engine, max_y, max_x)
            self.stdscr.refresh()
            return

        if engine.game_won:
            self._draw_victory_screen(engine, max_y, max_x)
            self.stdscr.refresh()
            return

        # Layout boundaries (map draws cols 1..65, gutter at 66, divider at 67, sidebar at 68+)
        map_width = 65
        map_height = 11
        sidebar_x = map_width + 3
        sidebar_width = max_x - sidebar_x - 1

        # 1. Top Header
        self._draw_header(engine, max_x)

        # 2. Dungeon Viewport
        self._draw_map(engine, start_y=2, start_x=1)

        # 3. Sidebar (Quest Log & Vim Spellbook)
        self._draw_sidebar(engine, start_y=2, start_x=sidebar_x, width=sidebar_width, height=max_y - 6)

        # 4. Message Log (Bottom Left)
        log_y = map_height + 3
        log_height = max(3, max_y - log_y - 2)
        self._draw_message_log(engine, start_y=log_y, start_x=1, width=map_width, height=log_height)

        # 5. Status Bar and Command Line
        self._draw_status_bar(engine, parser, max_y, max_x)

        self.stdscr.refresh()

    def _format_timer(self, remaining: float) -> str:
        secs = max(0, int(remaining + 0.999))
        mins, rem = divmod(secs, 60)
        return f"TIME {mins:02d}:{rem:02d}"

    def _draw_header(self, engine: GameEngine, max_x: int):
        diff_badge = f"[{engine.difficulty.upper()}]"
        header_text = f" VIM-CRAWLER: {engine.level.title} {diff_badge} "
        remaining = engine.get_time_remaining()
        try:
            self.stdscr.attron(curses.A_BOLD | curses.color_pair(CP_TITLE))
            self.stdscr.addstr(0, 1, header_text[: max(0, max_x - 2)])
            self.stdscr.attroff(curses.A_BOLD | curses.color_pair(CP_TITLE))
            if remaining is not None:
                timer_text = f" {self._format_timer(remaining)} "
                timer_x = max(1, max_x - len(timer_text) - 1)
                timer_attr = (
                    curses.A_BOLD | curses.color_pair(CP_ALERT)
                    if remaining <= 15.0
                    else curses.A_BOLD | curses.color_pair(CP_ITEM)
                )
                self.stdscr.addstr(0, timer_x, timer_text[: max(0, max_x - timer_x)], timer_attr)
            else:
                sub_text = f" [{engine.level.subtitle}] "
                sub_x = min(max_x - len(sub_text) - 1, len(header_text) + 2)
                if sub_x > len(header_text) + 1:
                    self.stdscr.addstr(0, sub_x, sub_text[: max(0, max_x - sub_x)], curses.color_pair(CP_INFO))
        except curses.error:
            pass

    def _draw_map(self, engine: GameEngine, start_y: int, start_x: int):
        py, px = engine.player_pos
        search_coords = set(engine.search_matches)

        for y, row in enumerate(engine.grid):
            for x, char in enumerate(row):
                screen_y = start_y + y
                screen_x = start_x + x

                # Cursor/Player position
                if (y, x) == (py, px):
                    attr = curses.A_BOLD | curses.color_pair(CP_PLAYER)
                    char_to_draw = "@"
                elif (y, x) in search_coords:
                    attr = curses.A_REVERSE | curses.color_pair(CP_SEARCH)
                    char_to_draw = char
                elif char == "#":
                    attr = curses.color_pair(CP_WALL)
                    char_to_draw = "█" if curses.has_colors() else "#"
                elif char in (">", "<"):
                    attr = curses.A_BOLD | curses.color_pair(CP_STAIRS)
                    char_to_draw = char
                elif char in ("*", "&"):
                    attr = curses.A_BOLD | curses.color_pair(CP_ITEM)
                    char_to_draw = char
                elif char in ("s", "B"):
                    attr = curses.A_BOLD | curses.color_pair(CP_ENEMY)
                    char_to_draw = char
                elif char in ("+", "/"):
                    attr = curses.A_BOLD | curses.color_pair(CP_DOOR)
                    char_to_draw = char
                else:
                    attr = curses.color_pair(CP_FLOOR)
                    char_to_draw = char

                try:
                    self.stdscr.addstr(screen_y, screen_x, char_to_draw, attr)
                except curses.error:
                    pass

    def _draw_sidebar(self, engine: GameEngine, start_y: int, start_x: int, width: int, height: int):
        if width <= 5:
            return

        content_w = max(8, width - 1)

        def safe_add(y_off, text, attr=0):
            if y_off < height:
                try:
                    self.stdscr.addstr(start_y + y_off, start_x, text[:content_w], attr)
                except curses.error:
                    pass

        def add_wrapped(y_off, prefix, text, attr, max_y_off):
            wrapped = textwrap.wrap(text, width=max(6, content_w - len(prefix))) or [""]
            indent = " " * len(prefix)
            for idx, part in enumerate(wrapped):
                if y_off >= max_y_off:
                    break
                safe_add(y_off, (prefix if idx == 0 else indent) + part, attr)
                y_off += 1
            return y_off

        # Border separator
        for y in range(start_y, start_y + height):
            try:
                self.stdscr.addstr(y, start_x - 1, "│", curses.color_pair(CP_BORDER))
            except curses.error:
                pass

        # Reserve bottom row for stats
        stats_limit = max(1, height - 2)
        y_off = 0
        safe_add(y_off, "📜 QUEST OBJECTIVES", curses.A_BOLD | curses.color_pair(CP_TITLE))
        y_off += 1

        obj_limit = min(stats_limit, 7)
        for obj in engine.level.objectives:
            y_off = add_wrapped(y_off, "• ", obj, curses.color_pair(CP_DEFAULT), obj_limit)
            if y_off >= obj_limit:
                break

        y_off += 1
        if y_off < stats_limit:
            safe_add(y_off, "⚔️ UNLOCKED VIM POWERS", curses.A_BOLD | curses.color_pair(CP_SUCCESS))
            y_off += 1

        cmd_limit = min(stats_limit, y_off + len(engine.level.allowed_commands))
        for cmd in engine.level.allowed_commands:
            if y_off >= stats_limit:
                break
            safe_add(y_off, f" {cmd}", curses.color_pair(CP_INFO))
            y_off += 1

        y_off += 1
        if y_off < stats_limit:
            safe_add(y_off, "💡 HINTS & CODEX", curses.A_BOLD | curses.color_pair(CP_ITEM))
            y_off += 1
            for hint in engine.level.hints:
                y_off = add_wrapped(y_off, "- ", hint, curses.color_pair(CP_DEFAULT), stats_limit)
                if y_off >= stats_limit:
                    break

        stats_y = min(height - 1, max(y_off + 1, stats_limit))
        safe_add(
            stats_y,
            f"Keystrokes: {engine.keystrokes} | Arrow Strikes: {engine.arrow_key_strikes}",
            curses.color_pair(CP_ALERT if engine.arrow_key_strikes > 0 else CP_DEFAULT),
        )

    def _draw_message_log(self, engine: GameEngine, start_y: int, start_x: int, width: int, height: int):
        try:
            self.stdscr.addstr(start_y, start_x, "─" * width, curses.color_pair(CP_BORDER))
        except curses.error:
            pass

        for i, (msg, cat) in enumerate(engine.messages[-height:]):
            if cat == "warn":
                attr = curses.A_BOLD | curses.color_pair(CP_ALERT)
            elif cat == "success":
                attr = curses.A_BOLD | curses.color_pair(CP_SUCCESS)
            else:
                attr = curses.color_pair(CP_INFO)

            try:
                line_str = f" {msg}"[: width - 1]
                self.stdscr.addstr(start_y + 1 + i, start_x, line_str, attr)
            except curses.error:
                pass

    def _draw_status_bar(self, engine: GameEngine, parser: VimParser, max_y: int, max_x: int):
        # Line 1: Mode and Coordinates Status Bar (Reverse Video)
        status_y = max_y - 2
        mode_str = f" -- {parser.mode.value} -- "
        remaining = engine.get_time_remaining()
        timer_part = f" | {self._format_timer(remaining)}" if remaining is not None else ""
        pos_str = (
            f" [{engine.difficulty.upper()}]{timer_part} | "
            f"Ln {engine.player_pos[0] + 1}, Col {engine.player_pos[1] + 1} | Floor {engine.level.id}/9 "
        )
        fill_len = max(0, max_x - len(mode_str) - len(pos_str))
        status_line = mode_str + (" " * fill_len) + pos_str

        try:
            self.stdscr.addstr(status_y, 0, status_line[:max_x], curses.color_pair(CP_STATUS) | curses.A_BOLD)
        except curses.error:
            pass

        # Line 2: Ex Command Buffer / Pending Keystrokes
        cmd_y = max_y - 1
        pending = parser.get_status_buffer()
        if parser.mode == Mode.COMMAND:
            display_str = ":" + parser.input_buffer
        elif parser.mode == Mode.SEARCH:
            prefix = "/" if parser.search_direction == 1 else "?"
            display_str = prefix + parser.input_buffer
        else:
            display_str = pending if pending else "Type ':help' for grimoire, ':q' to quit, ':w' to save"

        try:
            self.stdscr.addstr(cmd_y, 0, display_str[:max_x], curses.color_pair(CP_DEFAULT))
        except curses.error:
            pass

    def _draw_help_modal(self, max_y: int, max_x: int):
        box_w = min(76, max_x - 4)
        box_h = min(22, max_y - 2)
        start_y = (max_y - box_h) // 2
        start_x = (max_x - box_w) // 2

        # Draw box background
        for y in range(start_y, start_y + box_h):
            try:
                self.stdscr.addstr(y, start_x, " " * box_w, curses.color_pair(CP_STATUS))
            except curses.error:
                pass

        help_lines = [
            "  VIM-CRAWLER: THE SACRED GRIMOIRE (Press <Esc> or 'q' to close)",
            "═" * (box_w - 2),
            "  MODES OF REALITY:",
            "  • NORMAL: Move & run commands (default). Press <Esc> to return here.",
            "  • INSERT: Press 'i', 'a', or 'cw' to type text, then press <Esc>.",
            "  • EX (:): Commands like :w (save), :q (quit), :help, :%s/a/b/g",
            "  • SEARCH: '/' forward or '?' backward, then 'n' (next) / 'N' (prev)",
            "",
            "  MOTIONS & NAVIGATION:",
            "  • h: Left  |  j: Down  |  k: Up  |  l: Right (right hand on j,k,l)",
            "  • w: Next word   |  b: Back word    |  e: End of word",
            "  • 0: Line start  |  $: Line end     |  ^: First non-space",
            "  • gg / G: Top / bottom of floor     |  [count]motion (e.g. 5j, 3w)",
            "  • f{c} / F{c}: Find char fwd / back |  t{c} / T{c}: Till char",
            "",
            "  OPERATORS & EDITING:",
            "  • x: Delete char / squash bug      • u: Undo last edit",
            "  • dw: Delete word                  • dd: Delete line (2dd, 3dd)",
            "  • cw: Change word (-> INSERT)      • r{c}: Replace single char",
            "  • yw / yy: Yank word / line        • p / P: Put after / before",
            "  • :%s/old/new/g : Global replace across the entire chamber",
        ]

        bold_rows = {0, 2, 8, 15}
        for i, line in enumerate(help_lines):
            if i < box_h:
                try:
                    self.stdscr.addstr(
                        start_y + i,
                        start_x + 1,
                        line[: box_w - 2],
                        curses.color_pair(CP_STATUS) | (curses.A_BOLD if i in bold_rows else 0),
                    )
                except curses.error:
                    pass

    def _draw_timeout_screen(self, engine: GameEngine, max_y: int, max_x: int):
        banner = [
            "╔══════════════════════════════════════════════════╗",
            "║               TIME'S UP! YOU LOST!               ║",
            "║        THE CHAMBER COLLAPSED AROUND YOU!         ║",
            "╚══════════════════════════════════════════════════╝",
        ]
        lines = [
            f"Failed on: {engine.level.title} (Floor {engine.level.id}/9)",
            f"Difficulty: {engine.difficulty.upper()}  |  Time Limit: {engine.level.time_limit}s  |  Timeouts: {engine.timeouts}",
            "",
            "In Timed Mode, hesitation is fatal — trust your Vim muscle memory!",
            "",
            "Press [r] or [ENTER] to Retry This Chamber",
            "Press [n] to Start Over from Chapter I",
            "Press [q] to Quit",
        ]

        total_h = len(banner) + 2 + len(lines)
        start_y = max(1, (max_y - total_h) // 2)
        for i, line in enumerate(banner):
            try:
                x = max(0, (max_x - len(line)) // 2)
                self.stdscr.addstr(start_y + i, x, line[: max(0, max_x - x)], curses.color_pair(CP_ALERT) | curses.A_BOLD)
            except curses.error:
                pass

        y = start_y + len(banner) + 2
        for line in lines:
            try:
                x = max(0, (max_x - len(line)) // 2)
                attr = curses.A_BOLD | curses.color_pair(CP_ITEM) if "Retry" in line else curses.color_pair(CP_INFO)
                self.stdscr.addstr(y, x, line[: max(0, max_x - x)], attr)
                y += 1
            except curses.error:
                pass

    def _draw_victory_screen(self, engine: GameEngine, max_y: int, max_x: int):
        banner = [
            "  ██    ██ ██ ███    ███      ██████  ██████   █████  ███    ██ ██████   ",
            "  ██    ██ ██ ████  ████     ██       ██   ██ ██   ██ ████   ██ ██   ██  ",
            "  ██    ██ ██ ██ ████ ██     ██   ███ ██████  ███████ ██ ██  ██ ██   ██  ",
            "   ██  ██  ██ ██  ██  ██     ██    ██ ██   ██ ██   ██ ██  ██ ██ ██   ██  ",
            "    ████   ██ ██      ██      ██████  ██   ██ ██   ██ ██   ████ ██████   ",
            "                                                                         ",
            "           MASTER OF NORMAL, INSERT, AND COMMAND MODES                   ",
        ]

        start_y = max(1, (max_y - 20) // 2)
        for i, line in enumerate(banner):
            try:
                x = max(0, (max_x - len(line)) // 2)
                self.stdscr.addstr(start_y + i, x, line, curses.color_pair(CP_SUCCESS) | curses.A_BOLD)
            except curses.error:
                pass

        y = start_y + len(banner) + 1
        mode_summary = f"ON (Timeouts: {engine.timeouts})" if engine.timed_mode else "OFF"
        stats = [
            "Congratulations, Wanderer! You have conquered all 9 chambers.",
            f"Difficulty: {engine.difficulty.upper()}  |  Timed Mode: {mode_summary}",
            f"Total Keystrokes: {engine.keystrokes}",
            f"Arrow Key Strikes (Curse Violations): {engine.arrow_key_strikes}",
            f"Vim Purity Rating: {'GRANDMASTER (Zero Arrow Keys!)' if engine.arrow_key_strikes == 0 else 'ADEPT'}",
            "",
            "You are now ready to code at the speed of thought in Vim and Neovim.",
            "",
            "Type ':q' to exit back to your terminal, or ':w' to write your legacy.",
        ]

        for line in stats:
            try:
                x = max(0, (max_x - len(line)) // 2)
                self.stdscr.addstr(y, x, line, curses.color_pair(CP_INFO) | (curses.A_BOLD if "Purity" in line else 0))
                y += 1
            except curses.error:
                pass

    def draw_title_screen(self, engine: Optional[GameEngine] = None) -> bool:
        """
        Renders the retro title screen. Returns True if user wants to play,
        False if user wants to quit.
        Controls:
          [d] cycle difficulty (Easy / Medium / Hard)
          [t] toggle Timed Mode (OFF / ON)
          [ENTER] or [i] start
          [q] quit
          Secret: [v] / [V] cycle ASCII title banners
        """
        banner_idx = random.randrange(len(TITLE_BANNERS))
        diff_idx = DIFFICULTIES.index(engine.difficulty) if engine and engine.difficulty in DIFFICULTIES else 0
        timed_mode = engine.timed_mode if engine else False

        base_instructions = [
            "A Classic Dungeon Adventure to Master the Modality of Vim",
            "",
            "• Keep your hands on the Home Row: h, j, k, l",
            "• Leap across chasms with w, b, e",
            "• Slay bugs and barricades with x, dw, dd",
            "• Inscribe ancient spells with i, a, and <Esc>",
            "• Seek relics with /pattern and conquer with Ex commands (:)",
        ]

        while True:
            self.stdscr.erase()
            max_y, max_x = self.stdscr.getmaxyx()
            title_art = TITLE_BANNERS[banner_idx]
            diff_name = DIFFICULTIES[diff_idx].upper()
            timed_label = "ON (Race the Clock!)" if timed_mode else "OFF"

            footer_lines = [
                "",
                f"Difficulty [d]: < {diff_name} >    |    Timed Mode [t]: [ {timed_label} ]",
                "",
                "Press [ENTER] or [i] to Enter the Dungeon  |  Press [q] to Quit",
            ]
            all_lines = base_instructions + footer_lines

            total_height = len(title_art) + 2 + len(all_lines)
            start_y = max(1, (max_y - total_height) // 2)
            block_width = max(len(line) for line in title_art)
            base_x = max(0, (max_x - block_width) // 2)
            for i, line in enumerate(title_art):
                try:
                    self.stdscr.addstr(
                        start_y + i,
                        base_x,
                        line[: max(0, max_x - base_x)],
                        curses.color_pair(CP_TITLE) | curses.A_BOLD,
                    )
                except curses.error:
                    pass

            y = start_y + len(title_art) + 2

            for line in all_lines:
                try:
                    x = max(0, (max_x - len(line)) // 2)
                    if "Difficulty [d]:" in line:
                        color = (
                            CP_SUCCESS if diff_name == "EASY"
                            else CP_ITEM if diff_name == "MEDIUM"
                            else CP_ALERT
                        )
                        attr = curses.A_BOLD | curses.color_pair(color)
                    elif "Enter the Dungeon" in line:
                        attr = curses.A_BOLD
                    else:
                        attr = curses.color_pair(CP_INFO)
                    self.stdscr.addstr(y, x, line[: max(0, max_x - x)], attr)
                    y += 1
                except curses.error:
                    pass

            self.stdscr.refresh()

            key = self.stdscr.getch()
            if key == curses.KEY_RESIZE:
                try:
                    curses.update_lines_cols()
                except Exception:
                    pass
                continue
            elif key == ord("d") or key == ord("D"):
                diff_idx = (diff_idx + 1) % len(DIFFICULTIES)
            elif key == ord("t") or key == ord("T"):
                timed_mode = not timed_mode
            elif key == ord("v"):
                banner_idx = (banner_idx + 1) % len(TITLE_BANNERS)
            elif key == ord("V"):
                banner_idx = (banner_idx - 1) % len(TITLE_BANNERS)
            elif key in (10, 13, ord("i"), ord("I"), ord(" ")):
                if engine is not None:
                    chosen_diff = DIFFICULTIES[diff_idx]
                    engine.set_timed_mode(timed_mode)
                    if chosen_diff != engine.difficulty:
                        engine.set_difficulty(chosen_diff, reload_level=True)
                    else:
                        engine.reset_level_timer()
                return True
            elif key in (ord("q"), ord("Q"), 27):
                return False
