"""
Game Engine for VIM-CRAWLER.
Manages game state, turn updates, grid modifications, motion calculation,
operators, undo history, puzzles, and save/load system.
"""

import copy
import json
import os
import re
import time
from typing import List, Tuple, Dict, Optional, Any

from game.parser import ActionType, ParsedAction, Mode
from game.levels import Level, DIFFICULTIES, get_all_levels


class GameEngine:
    def __init__(self, difficulty: str = "easy", timed_mode: bool = False):
        self.difficulty: str = difficulty.lower() if difficulty in DIFFICULTIES else "easy"
        self.timed_mode: bool = bool(timed_mode)
        self.levels: List[Level] = get_all_levels(self.difficulty)
        self.current_level_idx: int = 0
        self.level: Level = self.levels[0]

        # Player stats & state
        self.player_pos: Tuple[int, int] = (0, 0)
        self.grid: List[str] = []
        self.hp: int = 100
        self.max_hp: int = 100
        self.inventory: List[str] = []
        self.floor_start_inventory: List[str] = []
        self.keystrokes: int = 0
        self.arrow_key_strikes: int = 0

        # Timer state (for Timed Mode)
        self.level_start_time: float = 0.0
        self.time_limit: float = 0.0
        self.time_expired: bool = False
        self.timeouts: int = 0
        self._pause_started: Optional[float] = None

        # Registers and search
        self.register_type: Optional[str] = None  # "line" or "word"
        self.register_content: str = ""
        self.search_matches: List[Tuple[int, int]] = []
        self.search_match_idx: int = -1
        self.last_search_query: str = ""

        # History and notifications
        self.undo_stack: List[Dict[str, Any]] = []
        self.messages: List[Tuple[str, str]] = []  # (message, category: 'info', 'warn', 'success')
        self.level_completed: bool = False
        self.game_won: bool = False
        self.show_help_modal: bool = False
        self.save_path: str = os.path.join(os.path.dirname(__file__), "..", "savegame.json")

        self.load_level(0)

    def set_difficulty(self, difficulty: str, reload_level: bool = True):
        diff = difficulty.lower() if isinstance(difficulty, str) else "easy"
        if diff not in DIFFICULTIES:
            diff = "easy"
        self.difficulty = diff
        self.levels = get_all_levels(self.difficulty)
        if reload_level:
            self.load_level(self.current_level_idx)

    def set_timed_mode(self, enabled: bool):
        self.timed_mode = bool(enabled)
        self.reset_level_timer()

    def reset_level_timer(self):
        self.time_limit = float(self.level.time_limit)
        self.level_start_time = time.monotonic()
        self.time_expired = False
        self._pause_started = None

    def set_help_modal(self, visible: bool):
        if visible and not self.show_help_modal:
            self._pause_started = time.monotonic()
        elif not visible and self.show_help_modal and self._pause_started is not None:
            paused_duration = time.monotonic() - self._pause_started
            self.level_start_time += paused_duration
            self._pause_started = None
        self.show_help_modal = visible

    def get_time_remaining(self) -> Optional[float]:
        if not self.timed_mode or self.game_won:
            return None
        now = self._pause_started if self._pause_started is not None else time.monotonic()
        elapsed = now - self.level_start_time
        return max(0.0, self.time_limit - elapsed)

    def check_timer(self) -> bool:
        """Checks whether the level timer has expired. Returns True if expired."""
        if not self.timed_mode or self.game_won or self.show_help_modal:
            return False
        if self.time_expired:
            return True
        remaining = self.get_time_remaining()
        if remaining is not None and remaining <= 0.0:
            self.time_expired = True
            self.timeouts += 1
            self.add_message("TIME'S UP! The dungeon collapsed before you finished!", "warn")
            return True
        return False

    def retry_current_level(self):
        """Restart the current puzzle with a fresh timer and restored floor inventory."""
        self.inventory = list(self.floor_start_inventory)
        self.time_expired = False
        self.load_level(self.current_level_idx)
        self.add_message("Floor reset! Race the clock and conquer this chamber!", "warn")

    def restart_game(self):
        """Start completely over from Chapter I."""
        self.inventory.clear()
        self.floor_start_inventory.clear()
        self.keystrokes = 0
        self.arrow_key_strikes = 0
        self.timeouts = 0
        self.game_won = False
        self.time_expired = False
        self.load_level(0)

    def add_message(self, text: str, category: str = "info"):
        self.messages.append((text, category))
        if len(self.messages) > 6:
            self.messages.pop(0)

    def load_level(self, idx: int):
        if 0 <= idx < len(self.levels):
            self.current_level_idx = idx
            self.level = copy.deepcopy(self.levels[idx])
            self.grid = [row for row in self.level.grid]
            self.player_pos = self.level.player_start
            self.floor_start_inventory = list(self.inventory)
            self.undo_stack.clear()
            self.level_completed = False
            self.search_matches.clear()
            self.search_match_idx = -1
            self.reset_level_timer()
            diff_label = self.difficulty.upper()
            self.add_message(f"Entering {self.level.title} [{diff_label}] - {self.level.subtitle}", "info")
            if self.timed_mode:
                self.add_message(f"TIMED MODE: Complete this chamber within {self.level.time_limit}s!", "warn")
            if self.level.id == 1:
                self.add_message("Remember: Arrow keys are cursed! Keep fingers on Home Row: h, j, k, l.", "warn")

    def save_undo_state(self):
        state = {
            "grid": list(self.grid),
            "player_pos": self.player_pos,
            "doors": copy.deepcopy(self.level.doors),
            "inventory": list(self.inventory),
            "metadata": copy.deepcopy(self.level.metadata),
        }
        self.undo_stack.append(state)
        if len(self.undo_stack) > 50:
            self.undo_stack.pop(0)

    def undo(self):
        if self.undo_stack:
            previous = self.undo_stack.pop()
            self.grid = list(previous["grid"])
            self.player_pos = previous["player_pos"]
            self.level.doors = copy.deepcopy(previous["doors"])
            self.inventory = list(previous["inventory"])
            self.level.metadata = copy.deepcopy(previous["metadata"])
            self.add_message("Time rewound! (Undo successful)", "success")
        else:
            self.add_message("Already at oldest change for this floor.", "warn")

    def execute_action(self, action: ParsedAction, parser_mode: Mode) -> bool:
        """
        Executes a ParsedAction. Returns True if the game loop should continue,
        False if the player wants to exit (:q).
        """
        self.keystrokes += 1

        if action.action_type == ActionType.ARROW_BLOCKED:
            self.arrow_key_strikes += 1
            direction = action.argument
            self.add_message(
                f"⚡ THE ARROW CURSE! A phantom repels your hand from the {direction} arrow! Use h, j, k, l!",
                "warn",
            )
            return True

        if action.action_type == ActionType.NOOP:
            return True

        if action.action_type == ActionType.UNDO:
            self.undo()
            return True

        if action.action_type == ActionType.MOVE:
            self._handle_motion(action.motion, action.count, action.argument)
            self._check_triggers()
            return True

        if action.action_type == ActionType.OPERATOR:
            self.save_undo_state()
            self._handle_operator(action.operator, action.motion, action.count)
            self._check_triggers()
            return True

        if action.action_type == ActionType.PUT:
            self.save_undo_state()
            self._handle_put(action.argument, action.count)
            self._check_triggers()
            return True

        if action.action_type == ActionType.REPLACE_CHAR:
            self.save_undo_state()
            self._handle_replace_char(action.argument, action.count)
            self._check_triggers()
            return True

        if action.action_type == ActionType.TOGGLE_CASE:
            self.save_undo_state()
            self._handle_toggle_case(action.count)
            self._check_triggers()
            return True

        if action.action_type == ActionType.INSERT_CHAR:
            self.save_undo_state()
            self._handle_insert_char(action.argument)
            return True

        if action.action_type == ActionType.INSERT_BACKSPACE:
            self.save_undo_state()
            self._handle_insert_backspace()
            return True

        if action.action_type == ActionType.INSERT_NEWLINE:
            self.save_undo_state()
            self._handle_insert_newline()
            return True

        if action.action_type == ActionType.SEARCH:
            self._handle_search(action.argument, action.count)
            self._check_triggers()
            return True

        if action.action_type == ActionType.SEARCH_NEXT:
            self._handle_search_cycle(forward=True)
            self._check_triggers()
            return True

        if action.action_type == ActionType.SEARCH_PREV:
            self._handle_search_cycle(forward=False)
            self._check_triggers()
            return True

        if action.action_type == ActionType.COMMAND:
            return self._handle_command(action.argument)

        if action.action_type == ActionType.MODE_CHANGE:
            if action.argument == Mode.INSERT:
                self.save_undo_state()
                # Motion adjustments for I, a, A, o, O
                motion = action.motion
                py, px = self.player_pos
                if motion == "I":
                    # jump to first non-blank
                    line = self.grid[py]
                    first_nb = len(line) - len(line.lstrip())
                    self.player_pos = (py, min(first_nb, max(0, len(line) - 1)))
                elif motion == "a":
                    # move 1 position right
                    self.player_pos = (py, min(px + 1, len(self.grid[py])))
                elif motion == "A":
                    # move to end of line
                    self.player_pos = (py, len(self.grid[py]))
                elif motion == "o":
                    # open line below
                    self.grid.insert(py + 1, " " * px)
                    self.player_pos = (py + 1, px)
                elif motion == "O":
                    # open line above
                    self.grid.insert(py, " " * px)
                    self.player_pos = (py, px)
                self.add_message("-- INSERT MODE -- (Press <Esc> to return to Normal mode)", "info")
            elif action.argument == Mode.NORMAL:
                self.add_message("-- NORMAL MODE --", "info")
                self._check_triggers()
            return True

        return True

    # =========================================================================
    # MOTIONS IMPLEMENTATION
    # =========================================================================
    def _handle_motion(self, motion: str, count: int, arg: Optional[Any] = None):
        for _ in range(count):
            py, px = self.player_pos
            row_len = len(self.grid[py]) if 0 <= py < len(self.grid) else 0

            if motion == "h":
                cand = (py, max(0, px - 1))
                if self._is_passable(cand):
                    self.player_pos = cand
                else:
                    self._report_collision(cand)
                    break
            elif motion == "l":
                cand = (py, min(row_len - 1, px + 1))
                if self._is_passable(cand):
                    self.player_pos = cand
                else:
                    self._report_collision(cand)
                    break
            elif motion == "j":
                new_y = min(len(self.grid) - 1, py + 1)
                new_len = len(self.grid[new_y])
                cand = (new_y, min(px, max(0, new_len - 1)))
                if self._is_passable(cand):
                    self.player_pos = cand
                else:
                    self._report_collision(cand)
                    break
            elif motion == "k":
                new_y = max(0, py - 1)
                new_len = len(self.grid[new_y])
                cand = (new_y, min(px, max(0, new_len - 1)))
                if self._is_passable(cand):
                    self.player_pos = cand
                else:
                    self._report_collision(cand)
                    break
            elif motion == "w":
                cand = self._find_next_word(py, px)
                if cand != (py, px) and self._is_passable(cand):
                    self.player_pos = cand
                else:
                    break
            elif motion == "b":
                cand = self._find_prev_word(py, px)
                if cand != (py, px) and self._is_passable(cand):
                    self.player_pos = cand
                else:
                    break
            elif motion == "e":
                cand = self._find_end_word(py, px)
                if cand != (py, px) and self._is_passable(cand):
                    self.player_pos = cand
                else:
                    break
            elif motion == "0":
                target_x = 0
                while target_x < row_len and not self._is_passable((py, target_x)):
                    target_x += 1
                self.player_pos = (py, min(row_len - 1, target_x))
            elif motion == "^":
                line = self.grid[py]
                target_x = 0
                while target_x < len(line) and (line[target_x].isspace() or not self._is_passable((py, target_x))):
                    target_x += 1
                self.player_pos = (py, min(len(line) - 1, target_x))
            elif motion == "$":
                target_x = row_len - 1
                while target_x >= 0 and not self._is_passable((py, target_x)):
                    target_x -= 1
                self.player_pos = (py, max(0, target_x))
            elif motion == "gg":
                cand = (0, min(px, len(self.grid[0]) - 1))
                if self._is_passable(cand):
                    self.player_pos = cand
            elif motion == "G":
                last_y = len(self.grid) - 1
                cand = (last_y, min(px, len(self.grid[last_y]) - 1))
                if self._is_passable(cand):
                    self.player_pos = cand
            elif motion == "f":
                cand = self._find_inline_char(py, px, arg, forward=True, till=False)
                if self._is_passable(cand):
                    self.player_pos = cand
            elif motion == "F":
                cand = self._find_inline_char(py, px, arg, forward=False, till=False)
                if self._is_passable(cand):
                    self.player_pos = cand
            elif motion == "t":
                cand = self._find_inline_char(py, px, arg, forward=True, till=True)
                if self._is_passable(cand):
                    self.player_pos = cand
            elif motion == "T":
                cand = self._find_inline_char(py, px, arg, forward=False, till=True)
                if self._is_passable(cand):
                    self.player_pos = cand

    def _report_collision(self, pos: Tuple[int, int]):
        target_char = self._char_at(pos)
        if target_char == "+":
            self.add_message("The heavy door [+] is locked shut! Solve the room's puzzle.", "warn")
        elif target_char == "#":
            self.add_message("You bump against an impassable stone wall [#].", "info")

    def _is_passable(self, pos: Tuple[int, int]) -> bool:
        y, x = pos
        if y < 0 or y >= len(self.grid):
            return False
        if x < 0 or x >= len(self.grid[y]):
            return False

        ch = self.grid[y][x]
        if ch == "#":
            return False
        if (y, x) in self.level.doors and self.level.doors[(y, x)]:
            return False
        return True

    def _char_at(self, pos: Tuple[int, int]) -> str:
        y, x = pos
        if 0 <= y < len(self.grid) and 0 <= x < len(self.grid[y]):
            return self.grid[y][x]
        return ""

    def _find_next_word(self, py: int, px: int) -> Tuple[int, int]:
        line = self.grid[py]
        idx = px
        while idx < len(line) and not line[idx].isspace():
            idx += 1
        while idx < len(line) and line[idx].isspace():
            idx += 1
        if idx < len(line) and self._is_passable((py, idx)):
            return (py, idx)

        for y in range(py + 1, len(self.grid)):
            l = self.grid[y]
            for m in re.finditer(r"\S+", l):
                col = m.start()
                if self._is_passable((y, col)):
                    return (y, col)
        return (py, px)

    def _find_prev_word(self, py: int, px: int) -> Tuple[int, int]:
        line = self.grid[py]
        words = [m.start() for m in re.finditer(r"\S+", line) if m.start() < px and self._is_passable((py, m.start()))]
        if words:
            return (py, words[-1])

        for y in range(py - 1, -1, -1):
            l = self.grid[y]
            words = [m.start() for m in re.finditer(r"\S+", l) if self._is_passable((y, m.start()))]
            if words:
                return (y, words[-1])
        return (py, px)

    def _find_end_word(self, py: int, px: int) -> Tuple[int, int]:
        line = self.grid[py]
        words_end = [m.end() - 1 for m in re.finditer(r"\S+", line) if m.end() - 1 > px and self._is_passable((py, m.end() - 1))]
        if words_end:
            return (py, words_end[0])

        for y in range(py + 1, len(self.grid)):
            l = self.grid[y]
            words_end = [m.end() - 1 for m in re.finditer(r"\S+", l) if self._is_passable((y, m.end() - 1))]
            if words_end:
                return (y, words_end[0])
        return (py, px)

    def _find_inline_char(self, py: int, px: int, target_char: str, forward: bool, till: bool) -> Tuple[int, int]:
        if not target_char:
            return (py, px)
        line = self.grid[py]
        if forward:
            idx = line.find(target_char, px + 1)
            if idx != -1:
                return (py, idx - 1 if till else idx)
        else:
            idx = line.rfind(target_char, 0, px)
            if idx != -1:
                return (py, idx + 1 if till else idx)
        self.add_message(f"Character '{target_char}' not found on this line.", "info")
        return (py, px)

    def _clamp_to_passable(self, py: int, px: int) -> Tuple[int, int]:
        if not self.grid:
            return (0, 0)
        py = max(0, min(py, len(self.grid) - 1))
        row_len = len(self.grid[py])
        if row_len == 0:
            return (py, 0)
        px = max(0, min(px, row_len - 1))
        if self._is_passable((py, px)):
            return (py, px)
        for offset in range(1, row_len):
            if px - offset >= 0 and self._is_passable((py, px - offset)):
                return (py, px - offset)
            if px + offset < row_len and self._is_passable((py, px + offset)):
                return (py, px + offset)
        return (py, px)

    def _find_word_end_for_operator(self, py: int, px: int) -> int:
        """Find end column for word operators (dw/yw) on the current line without eating walls or stairs."""
        line = self.grid[py]
        idx = px
        if idx < len(line) and line[idx] in ("#", ">"):
            return px
        if idx < len(line) and not line[idx].isspace():
            while idx < len(line) and not line[idx].isspace() and line[idx] not in ("#", ">"):
                idx += 1
        while idx < len(line) and line[idx].isspace():
            idx += 1
        return idx

    # =========================================================================
    # OPERATORS IMPLEMENTATION
    # =========================================================================
    def _handle_operator(self, op: str, motion: Optional[str], count: int):
        py, px = self.player_pos

        if op == "x":
            # Delete character under cursor
            line = list(self.grid[py])
            if px < len(line):
                for _ in range(count):
                    if px < len(line):
                        deleted_char = line.pop(px)
                        # Check enemy hit on Chapter IV
                        if self.level.id == 4 and deleted_char in ("s", "B"):
                            self.add_message(f"SQUASHED! You eliminated '{deleted_char}'!", "success")
                self.grid[py] = "".join(line)
                self.player_pos = self._clamp_to_passable(py, px)
            return

        if op == "X":
            # Delete character before cursor
            line = list(self.grid[py])
            if px > 0:
                for _ in range(count):
                    if px > 0:
                        px -= 1
                        line.pop(px)
                self.grid[py] = "".join(line)
                self.player_pos = self._clamp_to_passable(py, px)
            return

        if op == "d":
            if motion == "d":
                # Delete entire line (dd)
                for _ in range(count):
                    if 0 <= py < len(self.grid):
                        yanked = self.grid.pop(py)
                        self.register_type = "line"
                        self.register_content = yanked
                        self.add_message("Slashed line! (yanked to register)", "info")
                        if "BBBB" in yanked:
                            self.add_message("CLEAVED! The thick barricade collapsed under your blade!", "success")
                        if ">" in yanked:
                            self.add_message("Whoa! You deleted the exit stairs [>]! Press 'u' to undo.", "warn")
                if not self.grid:
                    self.grid = [""]
                self.player_pos = self._clamp_to_passable(py, px)

            elif motion == "w":
                # Delete word forward (dw)
                total_deleted = ""
                for _ in range(count):
                    line = self.grid[py]
                    if px >= len(line):
                        break
                    end_x = self._find_word_end_for_operator(py, px)
                    if end_x <= px:
                        break
                    deleted_slice = line[px:end_x]
                    total_deleted += deleted_slice
                    self.grid[py] = line[:px] + line[end_x:]
                if total_deleted:
                    self.register_type = "word"
                    self.register_content = total_deleted
                    self.add_message(f"Deleted word '{total_deleted.strip()}'.", "info")
                    word_beasts = self.level.metadata.get("word_beasts", ("GLITCH", "BUG", "ERROR"))
                    if any(w in total_deleted for w in word_beasts):
                        self.add_message("BANISHED! The word-beast was banished from reality!", "success")
                    if "BBBB" in total_deleted:
                        self.add_message("CLEAVED! The thick barricade collapsed under your blade!", "success")
                self.player_pos = self._clamp_to_passable(py, px)

            elif motion == "$":
                # Delete to end of line (d$)
                line = self.grid[py]
                self.register_type = "word"
                self.register_content = line[px:]
                self.grid[py] = line[:px]
                self.player_pos = self._clamp_to_passable(py, max(0, px - 1))

            elif motion == "0":
                # Delete to start of line (d0)
                line = self.grid[py]
                self.register_type = "word"
                self.register_content = line[:px]
                self.grid[py] = line[px:]
                self.player_pos = self._clamp_to_passable(py, 0)

        elif op == "c":
            # Change operator (deletes target range and parser switches to INSERT mode)
            if motion in ("w", "e"):
                total_deleted = ""
                for _ in range(count):
                    line = self.grid[py]
                    if px >= len(line) or line[px] in ("#", ">"):
                        break
                    idx = px
                    if line[idx].isalnum() or line[idx] == "_":
                        while idx < len(line) and (line[idx].isalnum() or line[idx] == "_"):
                            idx += 1
                    elif not line[idx].isspace():
                        while (
                            idx < len(line)
                            and not line[idx].isspace()
                            and not line[idx].isalnum()
                            and line[idx] not in ("_", "#", ">")
                        ):
                            idx += 1
                    else:
                        while idx < len(line) and line[idx].isspace():
                            idx += 1
                    if idx <= px:
                        break
                    total_deleted += line[px:idx]
                    self.grid[py] = line[:px] + line[idx:]
                if total_deleted:
                    self.register_type = "word"
                    self.register_content = total_deleted
                self.player_pos = (py, min(px, len(self.grid[py])))
                self.add_message("-- INSERT MODE -- (Type replacement, then press <Esc>)", "info")
            elif motion == "c":
                line = self.grid[py]
                self.register_type = "line"
                self.register_content = line
                if line.startswith("#") and line.endswith("#") and len(line) >= 2:
                    self.grid[py] = "#  #"
                    self.player_pos = (py, 2)
                else:
                    self.grid[py] = ""
                    self.player_pos = (py, 0)
                self.add_message("-- INSERT MODE -- (Press <Esc> to return to Normal mode)", "info")
            elif motion == "$":
                line = self.grid[py]
                end_x = len(line) - 1 if line.endswith("#") else len(line)
                if px < end_x:
                    self.register_type = "word"
                    self.register_content = line[px:end_x]
                    self.grid[py] = line[:px] + line[end_x:]
                self.player_pos = (py, px)
                self.add_message("-- INSERT MODE -- (Press <Esc> to return to Normal mode)", "info")
            elif motion == "0":
                line = self.grid[py]
                start_x = 1 if line.startswith("#") else 0
                if start_x < px:
                    self.register_type = "word"
                    self.register_content = line[start_x:px]
                    self.grid[py] = line[:start_x] + line[px:]
                    self.player_pos = (py, start_x)
                self.add_message("-- INSERT MODE -- (Press <Esc> to return to Normal mode)", "info")

        elif op == "y":
            if motion == "y":
                # Yank line (yy)
                self.register_type = "line"
                self.register_content = self.grid[py]
                self.add_message(f"Yanked entire line into register: '{self.register_content[:20]}...'", "info")
            elif motion == "w":
                # Yank word (yw)
                line = self.grid[py]
                end_x = self._find_word_end_for_operator(py, px)
                self.register_type = "word"
                self.register_content = line[px:end_x].strip()
                self.add_message(f"Yanked word into register: '{self.register_content}'", "success")

    def _handle_put(self, direction: str, count: int):
        if not self.register_content:
            self.add_message("Nothing in register to put!", "warn")
            return

        py, px = self.player_pos
        if self.register_type == "line":
            target_y = py + 1 if direction == "after" else py
            for _ in range(count):
                self.grid.insert(target_y, self.register_content)
            self.player_pos = (target_y, 0)
            self.add_message("Put line from register.", "info")
        else:
            line = self.grid[py]
            paste_idx = px + 1 if direction == "after" else px
            insert_str = self.register_content * count
            self.grid[py] = line[:paste_idx] + insert_str + line[paste_idx:]
            self.player_pos = (py, paste_idx + len(insert_str) - 1)
            self.add_message(f"Put '{insert_str}' into line.", "info")

        # Level 8: Data-driven Bridge check (supports single & multi-gap difficulties)
        if self.level.id == 8:
            gaps = self.level.metadata.get("gaps", [])
            repaired_now = False
            for gap in gaps:
                if (
                    not gap.get("repaired")
                    and gap["stone"] in self.register_content
                    and py == gap["row"]
                    and gap["col_min"] <= px <= gap["col_max"]
                ):
                    gap["repaired"] = True
                    repaired_now = True

            if repaired_now:
                # Reconstruct bridge row cleanly from original template so remaining gaps stay aligned
                bridge_row = self.level.grid[py]
                for gap in gaps:
                    if gap.get("repaired") and gap["row"] == py:
                        bridge_row = bridge_row.replace(gap["old_text"], gap["new_text"], 1)
                self.grid[py] = bridge_row
                self.player_pos = self._clamp_to_passable(py, px)

                if all(g.get("repaired") for g in gaps):
                    self.level.metadata["bridge_repaired"] = True
                    if self.difficulty == "easy" and len(self.grid) > 7:
                        self.grid[5] = "#   =========================================================   #"
                        self.grid[6] = "#   Walking Pathway     [BRIDGE PAVED]  Grand Gate of Bram  >   #"
                        self.grid[7] = "#   =========================================================   #"
                    self.add_message("ARCH CONSTRUCTED! The bridge is fully paved across the chasm!", "success")
                else:
                    remaining_gaps = sum(1 for g in gaps if not g.get("repaired"))
                    self.add_message(
                        f"Span paved! {remaining_gaps} more chasm gap(s) remain to complete the bridge.",
                        "success",
                    )

    def _handle_replace_char(self, char: str, count: int):
        py, px = self.player_pos
        line = list(self.grid[py])
        if px < len(line):
            for i in range(count):
                if px + i < len(line):
                    line[px + i] = char
            self.grid[py] = "".join(line)
            self.add_message(f"Replaced character with '{char}'.", "info")

    def _handle_toggle_case(self, count: int):
        py, px = self.player_pos
        line = list(self.grid[py])
        for i in range(count):
            curr_x = px + i
            if curr_x < len(line):
                c = line[curr_x]
                line[curr_x] = c.lower() if c.isupper() else c.upper()
        self.grid[py] = "".join(line)
        self.player_pos = (py, min(px + count, len(self.grid[py]) - 1))

    # =========================================================================
    # INSERT MODE ACTIONS
    # =========================================================================
    def _handle_insert_char(self, char: str):
        py, px = self.player_pos
        line = self.grid[py]
        self.grid[py] = line[:px] + char + line[px:]
        self.player_pos = (py, px + 1)

    def _handle_insert_backspace(self):
        py, px = self.player_pos
        if px > 0:
            line = self.grid[py]
            self.grid[py] = line[: px - 1] + line[px:]
            self.player_pos = (py, px - 1)

    def _handle_insert_newline(self):
        py, px = self.player_pos
        line = self.grid[py]
        left = line[:px]
        right = line[px:]
        self.grid[py] = left
        self.grid.insert(py + 1, right)
        self.player_pos = (py + 1, 0)

    # =========================================================================
    # SEARCH IMPLEMENTATION
    # =========================================================================
    def _handle_search(self, query: str, direction: int):
        if not query:
            return
        self.last_search_query = query
        self.search_matches.clear()

        for y, row in enumerate(self.grid):
            for match in re.finditer(re.escape(query), row, re.IGNORECASE):
                self.search_matches.append((y, match.start()))

        if not self.search_matches:
            self.add_message(f"Pattern not found: {query}", "warn")
            return

        prefix = "/" if direction >= 0 else "?"
        self.add_message(f"Search {prefix}{query}: Found {len(self.search_matches)} matches. (n: next, N: prev)", "info")
        # Jump to closest match in direction
        py, px = self.player_pos
        if direction >= 0:
            self.search_match_idx = 0
            for i, (my, mx) in enumerate(self.search_matches):
                if (my > py) or (my == py and mx > px):
                    self.search_match_idx = i
                    break
        else:
            self.search_match_idx = len(self.search_matches) - 1
            for i in range(len(self.search_matches) - 1, -1, -1):
                my, mx = self.search_matches[i]
                if (my < py) or (my == py and mx < px):
                    self.search_match_idx = i
                    break
        self.player_pos = self.search_matches[self.search_match_idx]

    def _handle_search_cycle(self, forward: bool):
        if not self.search_matches:
            if self.last_search_query:
                self._handle_search(self.last_search_query, 1)
            else:
                self.add_message("No previous search pattern.", "warn")
            return

        if forward:
            self.search_match_idx = (self.search_match_idx + 1) % len(self.search_matches)
        else:
            self.search_match_idx = (self.search_match_idx - 1) % len(self.search_matches)

        self.player_pos = self.search_matches[self.search_match_idx]
        self.add_message(f"Match {self.search_match_idx + 1} of {len(self.search_matches)}", "info")

    # =========================================================================
    # EX COMMANDS IMPLEMENTATION
    # =========================================================================
    def _handle_command(self, cmd: str) -> bool:
        cmd = cmd.strip()

        if cmd in ("q", "quit", "q!"):
            self.add_message("Quitting Vim-Crawler...", "info")
            return False

        if cmd in ("w", "write"):
            self.save_game()
            return True

        if cmd in ("wq", "x"):
            self.save_game()
            return False

        if cmd in ("h", "help"):
            self.set_help_modal(not self.show_help_modal)
            return True

        if cmd.isdigit():
            target_line = int(cmd) - 1
            if 0 <= target_line < len(self.grid):
                self.player_pos = (target_line, 0)
                self.add_message(f"Jumped to line {cmd}", "info")
            return True

        # Global or line substitution :%s/old/new/g or :s/old/new/g
        sub_match = re.match(r"^(%?)s/([^/]+)/([^/]*)(?:/([gi]*))?$", cmd)
        if sub_match:
            is_global, pattern, replacement, flags = sub_match.groups()
            flags = flags or ""
            regex_flags = re.IGNORECASE if "i" in flags else 0
            count_subs = 0

            target_lines = range(len(self.grid)) if is_global == "%" else [self.player_pos[0]]
            for y in target_lines:
                orig = self.grid[y]
                new_line, num = re.subn(pattern, replacement, orig, flags=regex_flags)
                if num > 0:
                    self.grid[y] = new_line
                    count_subs += num

            self.add_message(f"Substituted {count_subs} occurrences of '{pattern}' with '{replacement}'.", "success")

            # Check Level 9 substitute win condition (supports multi-curse difficulties)
            if self.level.id == 9:
                required_subs = self.level.metadata.get(
                    "required_subs",
                    [{"old": "darkness", "new": "light", "done": False}],
                )
                matched_any = False
                for req in required_subs:
                    if pattern == req["old"] and replacement == req["new"]:
                        req["done"] = True
                        matched_any = True
                if all(req.get("done") for req in required_subs):
                    self.level.metadata["curse_banished"] = True
                    self.add_message("⚡ THE RADIANCE DISPELS THE CURSE! All shadows have become blinding light!", "success")
                elif matched_any:
                    left = [f"{r['old']}->{r['new']}" for r in required_subs if not r.get("done")]
                    self.add_message(f"Curse weakened! Remaining rituals: {', '.join(left)}", "success")
            return True

        self.add_message(f"Not an editor command: :{cmd}", "warn")
        return True

    def _unlock_doors_and_reveal_stairs(self, message: str):
        for (dy, dx) in list(self.level.doors.keys()):
            self.level.doors[(dy, dx)] = False
            if 0 <= dy < len(self.grid):
                line = list(self.grid[dy])
                if dx < len(line) and line[dx] == "+":
                    line[dx] = "/"
                    self.grid[dy] = "".join(line)

        if self.level.metadata.get("hidden_stairs"):
            sy, sx = self.level.stairs_pos
            if 0 <= sy < len(self.grid):
                line = list(self.grid[sy])
                label = "Stairs: >"
                label_start = sx - len(label) + 1
                if label_start >= 1 and sx < len(line) and all(c == " " for c in line[label_start : sx + 1]):
                    line[label_start : sx + 1] = list(label)
                elif sx < len(line):
                    line[sx] = ">"
                self.grid[sy] = "".join(line)
        self.add_message(message, "success")

    # =========================================================================
    # PUZZLE & TRIGGER CHECKS
    # =========================================================================
    def _check_triggers(self):
        py, px = self.player_pos

        # Item pickup (exact match, or any tile of a 3-char 'KEY' rune)
        picked_coord = None
        if (py, px) in self.level.items:
            picked_coord = (py, px)
        else:
            for iy, ix in self.level.items:
                if iy == py and ix <= px < ix + 3 and self.grid[iy][ix : ix + 3] == "KEY":
                    picked_coord = (iy, ix)
                    break

        if picked_coord is not None:
            iy, ix = picked_coord
            item_name = self.level.items.pop(picked_coord)
            self.inventory.append(item_name)
            self.add_message(f"Found relic: [{item_name}]!", "success")
            # Replace item tile (or full 'KEY' word) with floor
            line = list(self.grid[iy])
            if "".join(line[ix : ix + 3]) == "KEY":
                line[ix : ix + 3] = [".", ".", "."]
            else:
                line[ix] = "."
            self.grid[iy] = "".join(line)

            if self.level.id == 1:
                if not self.level.items:
                    self.add_message("All crypt relics collected! The way to the stairs is open.", "success")
                else:
                    self.add_message(f"{len(self.level.items)} more relic(s) [*] remain in this crypt.", "info")
            elif self.level.id == 7:
                if not self.level.items:
                    self.add_message("All keys collected! The stairway glows brightly.", "success")
                else:
                    self.add_message(f"{len(self.level.items)} more golden KEY(s) remain (/KEY, n).", "info")

        # Level 5: Spell Tablet Check (supports 1 or more required words)
        if self.level.id == 5 and any(self.level.doors.values()):
            required_words = self.level.metadata.get(
                "required_words",
                [{"line": self.level.metadata.get("target_line", 5), "word": self.level.metadata.get("required_word", "OPEN")}],
            )
            full_grid_text = "\n".join(self.grid)
            all_inscribed = True
            for req in required_words:
                line_idx = req["line"]
                word = req["word"]
                in_target = 0 <= line_idx < len(self.grid) and word in self.grid[line_idx]
                if not in_target and word not in full_grid_text:
                    all_inscribed = False
                    break
            if all_inscribed:
                self._unlock_doors_and_reveal_stairs(
                    "THE INCANTATION SINGS TRUE! The Door of Truth swings open [/] and the stairs [>] appear!"
                )

        # Level 6: Lock Rune Check (supports 1 or more required runes)
        if self.level.id == 6 and any(self.level.doors.values()):
            required_runes = self.level.metadata.get(
                "required_runes",
                [{"line": self.level.metadata.get("target_line", 4), "rune": f"[{self.level.metadata.get('required_rune', 'opened')}]"}],
            )
            all_transmuted = True
            for req in required_runes:
                line_idx = req["line"]
                rune = req["rune"]
                # Match the rune on the target line (ignore the instructional hint in parens)
                if not (0 <= line_idx < len(self.grid) and self.grid[line_idx].split("(")[0].find(rune) != -1):
                    all_transmuted = False
                    break
            if all_transmuted:
                self._unlock_doors_and_reveal_stairs(
                    "RUNES TRANSMUTED! The vault door swings open [/] and the stairs [>] appear!"
                )

        # Stairs down [>] check (check the tile dynamically so edits shifting '>' still work)
        if self._char_at((py, px)) == ">":
            self._handle_stairs()

    def _handle_stairs(self):
        # Verify win conditions for each level
        if self.level.id == 1:
            if self.level.items:
                self.add_message(
                    f"A barrier blocks the stairs! Retrieve all remaining relics [*] first ({len(self.level.items)} left).",
                    "warn",
                )
                return

        elif self.level.id == 2:
            if self.level.items:
                self.add_message(
                    f"Collect all Void Runes [*] using w/b/e first ({len(self.level.items)} left).",
                    "warn",
                )
                return

        elif self.level.id == 3:
            if self.level.items:
                self.add_message(
                    f"Grab all Star Gems [*] before descending ({len(self.level.items)} left).",
                    "warn",
                )
                return

        elif self.level.id == 4:
            # Check if any enemies or barricades remain
            full_text = "".join(self.grid)
            word_beasts = self.level.metadata.get("word_beasts", ("GLITCH", "BUG", "ERROR"))
            if "s" in full_text or any(w in full_text for w in word_beasts):
                self.add_message("Vermin and word-beasts still infect the room! Cleanse them with 'x' and 'dw'.", "warn")
                return
            if "B" in full_text:
                self.add_message("The bramble barricade [B] still stands! Cleave it with 'dd'.", "warn")
                return

        elif self.level.id == 5:
            if any(self.level.doors.values()):
                self.add_message("The incantation is incomplete! Inscribe all required words in Insert mode first.", "warn")
                return

        elif self.level.id == 6:
            if any(self.level.doors.values()):
                self.add_message("The vault lock runes are still corrupted! Transmute them first.", "warn")
                return
            if self.level.items:
                self.add_message(f"Snipe all Star relics [*] using f*/F* first ({len(self.level.items)} left).", "warn")
                return

        elif self.level.id == 7:
            if self.level.items:
                self.add_message(
                    f"The stairs are sealed! Find all remaining golden KEYs (/KEY, n). ({len(self.level.items)} left)",
                    "warn",
                )
                return

        elif self.level.id == 8:
            if not self.level.metadata.get("bridge_repaired", False):
                self.add_message("The bridge is severed! Yank and put the bridge stone(s) across every gap.", "warn")
                return

        elif self.level.id == 9:
            if not self.level.metadata.get("curse_banished", False):
                required_subs = self.level.metadata.get("required_subs", [])
                left = [f":%s/{r['old']}/{r['new']}/g" for r in required_subs if not r.get("done")]
                hint = ", ".join(left) if left else ":%s/darkness/light/g"
                self.add_message(f"The altar is still cursed! Cast {hint} first.", "warn")
                return
            if not self.level.metadata.get("saved_once", False):
                self.add_message("Save your journey with ':w' before ascending!", "warn")
                return

        # Advance level!
        if self.current_level_idx + 1 < len(self.levels):
            self.load_level(self.current_level_idx + 1)
        else:
            self.game_won = True
            self.add_message("VICTORY! You have conquered the Temple of Modes and mastered Vim!", "success")

    # =========================================================================
    # SAVE AND LOAD SYSTEM
    # =========================================================================
    def save_game(self):
        data = {
            "difficulty": self.difficulty,
            "timed_mode": self.timed_mode,
            "current_level_idx": self.current_level_idx,
            "player_pos": self.player_pos,
            "hp": self.hp,
            "inventory": self.inventory,
            "keystrokes": self.keystrokes,
            "arrow_key_strikes": self.arrow_key_strikes,
            "grid": self.grid,
            "metadata": self.level.metadata,
        }
        try:
            with open(self.save_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
            if self.level.id == 9:
                self.level.metadata["saved_once"] = True
            self.add_message(f"\"savegame.json\" [Written] - Game progress saved! (:w)", "success")
        except Exception as e:
            self.add_message(f"Error saving game: {e}", "warn")

    def load_game(self) -> bool:
        if not os.path.exists(self.save_path):
            return False
        try:
            with open(self.save_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            saved_diff = data.get("difficulty", "easy")
            self.difficulty = saved_diff if saved_diff in DIFFICULTIES else "easy"
            self.timed_mode = bool(data.get("timed_mode", False))
            self.levels = get_all_levels(self.difficulty)
            self.current_level_idx = data.get("current_level_idx", 0)
            self.level = copy.deepcopy(self.levels[self.current_level_idx])
            self.grid = data.get("grid", self.level.grid)
            self.player_pos = tuple(data.get("player_pos", self.level.player_start))
            self.hp = data.get("hp", 100)
            self.inventory = data.get("inventory", [])
            self.floor_start_inventory = list(self.inventory)
            self.keystrokes = data.get("keystrokes", 0)
            self.arrow_key_strikes = data.get("arrow_key_strikes", 0)
            self.level.metadata = data.get("metadata", {})
            self.reset_level_timer()
            self.add_message(f"Game loaded from savefile! [{self.difficulty.upper()}]", "success")
            return True
        except Exception as e:
            self.add_message(f"Error loading savefile: {e}", "warn")
            return False
