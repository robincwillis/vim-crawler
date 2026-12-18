"""
Vim Command Parser for VIM-CRAWLER.
Implements a modal finite-state machine supporting Normal, Insert, Command, and Search modes.
Handles multi-character sequences, numeric counts (e.g., 3w, 2dd), operators (d, y, c, r),
inline searches (f, F, t, T), and ex commands (:w, :q, :help, /search).
"""

import curses
from dataclasses import dataclass
from enum import Enum
from typing import Optional, Any


class Mode(Enum):
    NORMAL = "NORMAL"
    INSERT = "INSERT"
    COMMAND = "COMMAND"  # Ex mode (starts with :)
    SEARCH = "SEARCH"    # Search forward (/) or backward (?)


class ActionType(Enum):
    MOVE = "MOVE"
    OPERATOR = "OPERATOR"
    MODE_CHANGE = "MODE_CHANGE"
    COMMAND = "COMMAND"
    SEARCH = "SEARCH"
    SEARCH_NEXT = "SEARCH_NEXT"
    SEARCH_PREV = "SEARCH_PREV"
    UNDO = "UNDO"
    REDO = "REDO"
    REPLACE_CHAR = "REPLACE_CHAR"
    TOGGLE_CASE = "TOGGLE_CASE"
    ARROW_BLOCKED = "ARROW_BLOCKED"
    INSERT_CHAR = "INSERT_CHAR"
    INSERT_BACKSPACE = "INSERT_BACKSPACE"
    INSERT_NEWLINE = "INSERT_NEWLINE"
    PUT = "PUT"
    NOOP = "NOOP"


@dataclass
class ParsedAction:
    action_type: ActionType
    motion: Optional[str] = None       # e.g., 'h', 'j', 'k', 'l', 'w', 'b', '$', '0'
    count: int = 1
    operator: Optional[str] = None     # e.g., 'd', 'y', 'c'
    argument: Optional[Any] = None     # e.g., character for 'f', 'r' or search query
    raw: str = ""


class VimParser:
    def __init__(self):
        self.mode = Mode.NORMAL
        self.count_buffer = ""
        self.pending_operator = ""     # 'd', 'y', 'c', 'g', 'f', 'F', 't', 'T', 'r'
        self.input_buffer = ""         # for : and / modes
        self.search_direction = 1      # 1 for forward (/), -1 for backward (?)
        self.last_search_query = ""

    def reset_pending(self):
        self.count_buffer = ""
        self.pending_operator = ""

    def get_status_buffer(self) -> str:
        """Returns the pending keys display for the bottom right HUD (e.g. '2d')."""
        if self.mode == Mode.COMMAND:
            return ":" + self.input_buffer
        elif self.mode == Mode.SEARCH:
            prefix = "/" if self.search_direction == 1 else "?"
            return prefix + self.input_buffer
        else:
            buf = self.count_buffer + self.pending_operator
            return buf

    def process_key(self, key: int) -> ParsedAction:
        """
        Takes an input keycode (from curses getch) and returns a ParsedAction.
        """
        # Global Escape: returns to Normal mode and clears buffers
        if key in (27,):  # ESC key
            if self.mode != Mode.NORMAL:
                self.mode = Mode.NORMAL
                self.input_buffer = ""
                self.reset_pending()
                return ParsedAction(ActionType.MODE_CHANGE, argument=Mode.NORMAL)
            else:
                self.reset_pending()
                return ParsedAction(ActionType.NOOP)

        # Handle Modes
        if self.mode == Mode.INSERT:
            return self._process_insert_mode(key)
        elif self.mode in (Mode.COMMAND, Mode.SEARCH):
            return self._process_line_input_mode(key)
        else:
            return self._process_normal_mode(key)

    def _process_insert_mode(self, key: int) -> ParsedAction:
        # Check for Backspace
        if key in (curses.KEY_BACKSPACE, 127, 8):
            return ParsedAction(ActionType.INSERT_BACKSPACE)
        # Check for Enter/Return
        elif key in (10, 13, curses.KEY_ENTER):
            return ParsedAction(ActionType.INSERT_NEWLINE)
        # Check for Arrow keys in insert mode
        elif key in (curses.KEY_LEFT, curses.KEY_RIGHT, curses.KEY_UP, curses.KEY_DOWN):
            direction = {
                curses.KEY_LEFT: "left",
                curses.KEY_RIGHT: "right",
                curses.KEY_UP: "up",
                curses.KEY_DOWN: "down",
            }.get(key, "arrow")
            return ParsedAction(ActionType.ARROW_BLOCKED, argument=direction)
        # Printable character
        elif 32 <= key <= 126:
            char = chr(key)
            return ParsedAction(ActionType.INSERT_CHAR, argument=char)
        return ParsedAction(ActionType.NOOP)

    def _process_line_input_mode(self, key: int) -> ParsedAction:
        # Enter executes the command
        if key in (10, 13, curses.KEY_ENTER):
            text = self.input_buffer.strip()
            mode_was = self.mode
            self.mode = Mode.NORMAL
            self.input_buffer = ""
            if mode_was == Mode.COMMAND:
                return ParsedAction(ActionType.COMMAND, argument=text)
            else:
                if text:
                    self.last_search_query = text
                return ParsedAction(ActionType.SEARCH, argument=self.last_search_query, count=self.search_direction)

        # Backspace edits input
        elif key in (curses.KEY_BACKSPACE, 127, 8):
            if len(self.input_buffer) > 0:
                self.input_buffer = self.input_buffer[:-1]
                return ParsedAction(ActionType.NOOP)
            else:
                # Cancel mode if backspacing on empty buffer
                self.mode = Mode.NORMAL
                return ParsedAction(ActionType.MODE_CHANGE, argument=Mode.NORMAL)

        # Printable character
        elif 32 <= key <= 126:
            self.input_buffer += chr(key)
            return ParsedAction(ActionType.NOOP)

        return ParsedAction(ActionType.NOOP)

    def _process_normal_mode(self, key: int) -> ParsedAction:
        # Check for Arrow Keys - The Classic Curse of Vim!
        if key in (curses.KEY_LEFT, curses.KEY_RIGHT, curses.KEY_UP, curses.KEY_DOWN):
            direction = {
                curses.KEY_LEFT: "left",
                curses.KEY_RIGHT: "right",
                curses.KEY_UP: "up",
                curses.KEY_DOWN: "down",
            }.get(key, "arrow")
            self.reset_pending()
            return ParsedAction(ActionType.ARROW_BLOCKED, argument=direction)

        # Non-ascii or special keys
        if key < 0 or key > 255:
            return ParsedAction(ActionType.NOOP)

        char = chr(key)

        # 1. Waiting for second character of multi-char operators (r, f, F, t, T)
        if self.pending_operator in ("r", "f", "F", "t", "T"):
            op = self.pending_operator
            self.pending_operator = ""
            count = int(self.count_buffer) if self.count_buffer else 1
            self.count_buffer = ""

            if op == "r":
                return ParsedAction(ActionType.REPLACE_CHAR, argument=char, count=count)
            else:
                return ParsedAction(ActionType.MOVE, motion=op, argument=char, count=count)

        # 2. Waiting for second character of 'g' (e.g., 'gg')
        if self.pending_operator == "g":
            self.pending_operator = ""
            count = int(self.count_buffer) if self.count_buffer else 1
            self.count_buffer = ""
            if char == "g":
                return ParsedAction(ActionType.MOVE, motion="gg", count=count)
            return ParsedAction(ActionType.NOOP)

        # 3. Waiting for motion after operator 'd', 'y', 'c'
        if self.pending_operator in ("d", "y", "c"):
            op = self.pending_operator
            self.pending_operator = ""
            count = int(self.count_buffer) if self.count_buffer else 1
            self.count_buffer = ""

            # Doubled operator: dd, yy, cc
            if char == op:
                if op == "c":
                    self.mode = Mode.INSERT
                return ParsedAction(ActionType.OPERATOR, operator=op, motion=op, count=count)
            elif char in ("w", "b", "e", "$", "0", "h", "j", "k", "l"):
                if op == "c":
                    self.mode = Mode.INSERT
                return ParsedAction(ActionType.OPERATOR, operator=op, motion=char, count=count)
            return ParsedAction(ActionType.NOOP)

        # 4. Digits for count buffer (Note: '0' by itself is beginning of line motion unless count > 0)
        if char.isdigit():
            if char == "0" and not self.count_buffer:
                # Motion: jump to column 0
                return ParsedAction(ActionType.MOVE, motion="0", count=1)
            else:
                self.count_buffer += char
                return ParsedAction(ActionType.NOOP)

        # Read accumulated count
        count = int(self.count_buffer) if self.count_buffer else 1

        # 5. Pending operator triggers
        if char in ("d", "y", "c", "g", "f", "F", "t", "T", "r"):
            self.pending_operator = char
            return ParsedAction(ActionType.NOOP)

        # Reset count for standalone commands
        self.count_buffer = ""

        # 6. Basic motions
        if char in ("h", "j", "k", "l", "w", "b", "e", "$", "^", "G"):
            return ParsedAction(ActionType.MOVE, motion=char, count=count)

        # 7. Single-key actions
        if char == "x":
            return ParsedAction(ActionType.OPERATOR, operator="x", count=count)
        elif char == "X":
            return ParsedAction(ActionType.OPERATOR, operator="X", count=count)
        elif char == "p":
            return ParsedAction(ActionType.PUT, argument="after", count=count)
        elif char == "P":
            return ParsedAction(ActionType.PUT, argument="before", count=count)
        elif char == "u":
            return ParsedAction(ActionType.UNDO, count=count)
        elif char == "~":
            return ParsedAction(ActionType.TOGGLE_CASE, count=count)
        elif char == "n":
            return ParsedAction(ActionType.SEARCH_NEXT, count=count)
        elif char == "N":
            return ParsedAction(ActionType.SEARCH_PREV, count=count)

        # 8. Mode changes: Insert / Append / Open
        if char == "i":
            self.mode = Mode.INSERT
            return ParsedAction(ActionType.MODE_CHANGE, motion="i", argument=Mode.INSERT)
        elif char == "I":
            self.mode = Mode.INSERT
            return ParsedAction(ActionType.MODE_CHANGE, motion="I", argument=Mode.INSERT)
        elif char == "a":
            self.mode = Mode.INSERT
            return ParsedAction(ActionType.MODE_CHANGE, motion="a", argument=Mode.INSERT)
        elif char == "A":
            self.mode = Mode.INSERT
            return ParsedAction(ActionType.MODE_CHANGE, motion="A", argument=Mode.INSERT)
        elif char == "o":
            self.mode = Mode.INSERT
            return ParsedAction(ActionType.MODE_CHANGE, motion="o", argument=Mode.INSERT)
        elif char == "O":
            self.mode = Mode.INSERT
            return ParsedAction(ActionType.MODE_CHANGE, motion="O", argument=Mode.INSERT)

        # 9. Ex mode and Search mode triggers
        if char == ":":
            self.mode = Mode.COMMAND
            self.input_buffer = ""
            return ParsedAction(ActionType.MODE_CHANGE, argument=Mode.COMMAND)
        elif char == "/":
            self.mode = Mode.SEARCH
            self.search_direction = 1
            self.input_buffer = ""
            return ParsedAction(ActionType.MODE_CHANGE, argument=Mode.SEARCH)
        elif char == "?":
            self.mode = Mode.SEARCH
            self.search_direction = -1
            self.input_buffer = ""
            return ParsedAction(ActionType.MODE_CHANGE, argument=Mode.SEARCH)

        return ParsedAction(ActionType.NOOP)
