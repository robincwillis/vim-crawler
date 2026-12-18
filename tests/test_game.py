"""
Comprehensive integration test for all 9 levels of VIM-CRAWLER.
Simulates player keystrokes and verifies that every chapter's puzzle
and progression can be solved as intended.
"""

import os
import sys
import tempfile

# Ensure repository root is importable when running `python3 tests/test_game.py` directly
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from game.engine import GameEngine
from game.parser import VimParser, ActionType, Mode, ParsedAction
from game.ui import TITLE_BANNERS, get_random_title_banner


def test_level_1():
    e = GameEngine()
    e.load_level(0)  # Chapter 1
    assert e.level.id == 1
    # Check initial position (2, 4)
    assert e.player_pos == (2, 4)

    # Trigger arrow curse check
    parser = VimParser()
    import curses
    act = parser.process_key(curses.KEY_UP)
    assert act.action_type == ActionType.ARROW_BLOCKED
    e.execute_action(act, parser.mode)
    assert e.arrow_key_strikes == 1
    assert "ARROW CURSE" in e.messages[-1][0]

    # Collect Home Row Scroll at (6, 26)
    # Give player the item
    e.player_pos = (6, 26)
    e._check_triggers()
    assert "Home Row Scroll" in e.inventory

    # Reach stairs at (2, 60)
    e.player_pos = (2, 60)
    e._handle_stairs()
    assert e.current_level_idx == 1  # Successfully advanced to Chapter 2!
    print("✓ Chapter 1 passed!")


def test_level_2():
    e = GameEngine()
    e.load_level(1)  # Chapter 2
    assert e.level.id == 2
    # Test word motion 'w'
    p = VimParser()
    act = p.process_key(ord("w"))
    e.execute_action(act, p.mode)
    # Should leap forward to start of next word
    assert e.player_pos[1] > 3
    print("✓ Chapter 2 word leap passed!")


def test_level_3():
    # Easy: '$' lands directly on Star Gem '*' without overshooting, and '0' lands on '>'
    e = GameEngine()
    e.load_level(2)  # Chapter 3
    p = VimParser()
    act = p.process_key(ord("$"))
    e.execute_action(act, p.mode)
    assert e.player_pos == (2, 63)
    assert "Star Gem" in e.inventory, "'$' should land directly on Star Gem without overshooting"

    # Test '0' to snap to start
    act = p.process_key(ord("0"))
    e.execute_action(act, p.mode)
    assert e.player_pos[1] <= 1  # Snapped back to start of corridor inside wall

    # Drop down to bottom tier and snap onto '>' with '0' to clear Chapter 3
    _send_keys(e, p, "5j0")
    assert e.current_level_idx == 3

    # Medium: '$' -> '2j' -> '0' -> '2j' -> '$' -> '2j' -> '0' clears Chapter 3 cleanly
    em = GameEngine(difficulty="medium")
    em.load_level(2)
    pm = VimParser()
    _send_keys(em, pm, "$2j02j$2j0")
    assert em.current_level_idx == 3

    # Hard: '$' -> '2j' -> '0' -> '2j' -> '$' -> '2j' -> '30h' -> '2j' -> '0' clears Chapter 3 cleanly
    eh = GameEngine(difficulty="hard")
    eh.load_level(2)
    ph = VimParser()
    _send_keys(eh, ph, "$2j02j$2j30h2j0")
    assert eh.current_level_idx == 3

    # Verify sidebar divider does not overwrite right wall at screen column 65
    from unittest.mock import patch
    from game.ui import CursesUI

    drawn = {}

    class GridScreen:
        def erase(self):
            drawn.clear()

        def getmaxyx(self):
            return (30, 120)

        def addstr(self, y, x, text, attr=0):
            for offset, ch in enumerate(text):
                drawn[(y, x + offset)] = ch

        def attron(self, attr):
            pass

        def attroff(self, attr):
            pass

        def refresh(self):
            pass

    ui = CursesUI.__new__(CursesUI)
    ui.stdscr = GridScreen()
    e_draw = GameEngine()
    e_draw.load_level(2)
    with patch("game.ui.curses.color_pair", return_value=0), patch("game.ui.curses.has_colors", return_value=True):
        ui.draw(e_draw, VimParser())
    # Row 0..9 of map draw at screen y=2..11, right wall is at screen x=65 (start_x=1 + col=64)
    for screen_y in range(2, 2 + len(e_draw.grid)):
        assert drawn.get((screen_y, 65)) == "█", f"Right wall missing at ({screen_y}, 65): got {drawn.get((screen_y, 65))!r}"
        assert drawn.get((screen_y, 67)) == "│", f"Sidebar divider missing at ({screen_y}, 67)"

    print("✓ Chapter 3 boundaries, direct '$'/0 hits, and right-wall rendering passed!")


def _send_keys(engine: GameEngine, parser: VimParser, keys: str):
    for ch in keys:
        act = parser.process_key(ord(ch))
        engine.execute_action(act, parser.mode)


def test_level_4():
    # --- Path 1: Intended path (x on spiders, dw on word-beasts, dd on barricade, walk to >) ---
    e = GameEngine()
    e.load_level(3)  # Chapter 4
    p = VimParser()

    # Squash all three 's' spiders with 'x'
    for col in (10, 17, 24):  # shifts left by 1 each time an 's' is deleted
        e.player_pos = (2, col)
        assert e.grid[2][col] == "s"
        _send_keys(e, p, "x")
        assert "SQUASHED" in e.messages[-1][0]
    assert "s" not in e.grid[2]

    # Banish [GLITCH], [BUG], [ERROR] with 'dw' and confirm right wall '#' is preserved
    e.player_pos = (4, 4)
    _send_keys(e, p, "dw")
    assert "GLITCH" not in e.grid[4]
    assert "BANISHED" in e.messages[-1][0]
    _send_keys(e, p, "dw")
    assert "BUG" not in e.grid[4]
    _send_keys(e, p, "dw")
    assert "ERROR" not in e.grid[4]
    assert e.grid[4].endswith("#")  # dw must not eat the wall
    assert e._is_passable(e.player_pos)

    # Stepping on '>' before clearing BBBBBBBBBBBBBBB should be blocked
    e.player_pos = (9, 59)
    e._check_triggers()
    assert e.current_level_idx == 3
    assert "barricade" in e.messages[-1][0].lower()

    # Move onto barricade row (7) and cleave with 'dd' — passage and '>' must remain!
    e.player_pos = (7, 24)
    _send_keys(e, p, "dd")
    assert "CLEAVED" in e.messages[-1][0]
    assert any(">" in row for row in e.grid), "dd on barricade row must not delete stairs '>'"
    assert e._is_passable(e.player_pos), "Player should remain in open passage after dd"

    # Walk down through passage to the vault and move onto '>' (now shifted up to row 8!)
    _send_keys(e, p, "j")
    assert ">" in e.grid[e.player_pos[0]]
    _send_keys(e, p, "f>")
    assert e.current_level_idx == 4, f"Expected advance to Chapter 5, got idx {e.current_level_idx}"

    # --- Path 2: Clearing barricade with 'dw' instead of 'dd' + shifted '>' completion ---
    e2 = GameEngine()
    e2.load_level(3)
    p2 = VimParser()
    for col in (10, 17, 24):
        e2.player_pos = (2, col)
        _send_keys(e2, p2, "x")
    e2.player_pos = (4, 4)
    _send_keys(e2, p2, "3dw")
    assert all(w not in e2.grid[4] for w in ("GLITCH", "BUG", "ERROR"))

    # Use 'dw' on BBBBBBBBBBBBBBB
    e2.player_pos = (7, 24)
    _send_keys(e2, p2, "dw")
    assert "B" not in "".join(e2.grid)
    assert e2._is_passable(e2.player_pos)

    # Even if we shift '>' left on row 9 (e.g. with '5x'), stepping on '>' must still clear level!
    _send_keys(e2, p2, "jj")
    assert e2.player_pos[0] == 9
    old_gt_col = e2.grid[9].index(">")
    _send_keys(e2, p2, "5x")
    new_gt_col = e2.grid[9].index(">")
    assert new_gt_col == old_gt_col - 5  # '>' shifted left!
    _send_keys(e2, p2, "f>")
    assert e2.current_level_idx == 4, "Stepping on shifted '>' must trigger level completion"

    # Also verify pulling '>' directly under the cursor with 'dw' clears the level!
    e2b = GameEngine()
    e2b.load_level(3)
    p2b = VimParser()
    for col in (10, 17, 24):
        e2b.player_pos = (2, col)
        _send_keys(e2b, p2b, "x")
    e2b.player_pos = (4, 4)
    _send_keys(e2b, p2b, "3dw")
    e2b.player_pos = (7, 24)
    _send_keys(e2b, p2b, "dw")
    _send_keys(e2b, p2b, "jj")
    _send_keys(e2b, p2b, "dw")  # deletes spaces up to '>', pulling '>' onto player
    assert e2b.current_level_idx == 4, "Pulling '>' onto cursor with 'dw' must trigger level completion"

    # --- Path 3: Accidental 'dd' on '>' line warns and 'u' cleanly restores it ---
    e3 = GameEngine()
    e3.load_level(3)
    p3 = VimParser()
    e3.player_pos = (9, 10)
    _send_keys(e3, p3, "dd")
    assert "deleted the exit stairs" in e3.messages[-1][0].lower()
    _send_keys(e3, p3, "u")
    assert any(">" in row for row in e3.grid)
    assert e3.player_pos == (9, 10)
    print("✓ Chapter 4 deletion combat, dd/dw paths, undo, and completion passed!")


def test_level_5():
    e = GameEngine()
    e.load_level(4)  # Chapter 5
    p = VimParser()
    assert (8, 20) in e.level.doors and e.level.doors[(8, 20)] is True
    assert "[+]" in e.grid[8] and ">" not in e.grid[8], "Stairs should be hidden while door is locked"

    # Solve spell tablet using real 'cwOPEN<Esc>' on the underscores!
    blank_col = e.grid[5].index("______")
    e.player_pos = (5, blank_col)
    _send_keys(e, p, "cwOPEN")
    assert p.mode == Mode.INSERT
    assert e.level.doors[(8, 20)] is True, "Door unlocks when returning to Normal mode with <Esc>"
    act = p.process_key(27)  # <Esc>
    e.execute_action(act, p.mode)
    assert p.mode == Mode.NORMAL
    assert '"OPEN";' in e.grid[5]
    assert e.level.doors[(8, 20)] is False
    assert "[/]" in e.grid[8] and "Stairs: >" in e.grid[8]  # Door switched to / and stairs appeared!
    print("✓ Chapter 5 insert mode, cw incantation, door flip & stair reveal passed!")


def test_level_6():
    e = GameEngine()
    e.load_level(5)  # Chapter 6
    p = VimParser()
    assert "[+]" in e.grid[7] and ">" not in e.grid[7], "Stairs should be hidden while vault is locked"
    # Change [closed] to [opened] using real 'cwopened<Esc>'!
    closed_col = e.grid[4].index("closed")
    e.player_pos = (4, closed_col)
    _send_keys(e, p, "cwopened")
    assert e.level.doors[(7, 17)] is True, "Vault unlocks on <Esc> so player sees [+] -> [/] and '>' appear"
    act = p.process_key(27)  # <Esc>
    e.execute_action(act, p.mode)
    assert "[opened]" in e.grid[4]
    assert e.level.doors[(7, 17)] is False
    assert "[/]" in e.grid[7] and "Stairs: >" in e.grid[7]  # Door switched to / and stairs appeared!
    print("✓ Chapter 6 transmutation, cw, door flip & stair reveal passed!")


def test_level_7():
    e = GameEngine()
    e.load_level(6)  # Chapter 7
    p = VimParser()

    # Search for KEY using real parser + execute_action (/KEY<Enter>)
    _send_keys(e, p, "/KEY\n")
    assert len(e.search_matches) == 2
    assert sum(1 for i in e.inventory if "Key" in i) == 1
    assert "KEY" not in e.grid[1]

    # Cycle to next key with 'n' — should automatically collect the second key
    _send_keys(e, p, "n")
    assert sum(1 for i in e.inventory if "Key" in i) == 2
    assert "KEY" not in e.grid[5]

    # Search for '/>' and confirm it completes Chapter 7 and advances to Chapter 8
    _send_keys(e, p, "/>\n")
    assert e.current_level_idx == 7, f"Expected advance to Chapter 8, got idx {e.current_level_idx}"

    # Also verify backward search (?KEY<Enter> then N) collects both keys
    e2 = GameEngine()
    e2.load_level(6)
    p2 = VimParser()
    _send_keys(e2, p2, "?KEY\n")
    assert e2.player_pos == (5, 60)
    assert sum(1 for i in e2.inventory if "Key" in i) == 1
    _send_keys(e2, p2, "N")
    assert e2.player_pos == (1, 60)
    assert sum(1 for i in e2.inventory if "Key" in i) == 2
    print("✓ Chapter 7 search, n/N key collection, and exit passed!")


def test_level_8():
    e = GameEngine()
    e.load_level(7)  # Chapter 8
    # Yank BRIDGE_STONE
    e.register_type = "word"
    e.register_content = "BRIDGE_STONE"
    # Put at gap
    e.player_pos = (6, 25)
    e._handle_put("after", 1)
    assert e.level.metadata["bridge_repaired"] is True
    print("✓ Chapter 8 yank & put passed!")


def test_level_9():
    with tempfile.TemporaryDirectory() as tmpdir:
        e = GameEngine()
        e.save_path = os.path.join(tmpdir, "savegame.json")
        e.load_level(8)  # Chapter 9
        # Run :%s/darkness/light/g
        e.execute_action(ParsedAction(ActionType.COMMAND, argument="%s/darkness/light/g"), Mode.NORMAL)
        assert e.level.metadata["curse_banished"] is True

        # Save game with :w
        e.execute_action(ParsedAction(ActionType.COMMAND, argument="w"), Mode.NORMAL)
        assert e.level.metadata["saved_once"] is True

        # Reach stairs
        e.player_pos = (9, 62)
        e._handle_stairs()
        assert e.game_won is True
    print("✓ Chapter 9 Boss ritual and Victory passed!")


def test_title_banners():
    assert len(TITLE_BANNERS) >= 5, "Expected at least 5 ASCII title banner variations"
    for idx, banner in enumerate(TITLE_BANNERS, start=1):
        assert len(banner) >= 3, f"Banner {idx} has too few rows"
        widths = {len(line) for line in banner}
        assert len(widths) == 1, f"Banner {idx} has inconsistent row widths: {[len(l) for l in banner]}"
        width = next(iter(widths))
        assert 1 <= width <= 78, f"Banner {idx} width {width} exceeds 80-col safe width (78)"
        for line in banner:
            assert "\t" not in line, f"Banner {idx} contains tab character"
            assert "\n" not in line and "\r" not in line, f"Banner {idx} contains newline"

    # Verify random selection returns valid banners and cycles across variations
    seen = {tuple(get_random_title_banner()) for _ in range(60)}
    assert len(seen) > 1, "get_random_title_banner() did not produce multiple variations"
    assert all(list(b) in TITLE_BANNERS for b in seen)

    # Verify secret 'v' / 'V' keystrokes cycle through every title banner in draw_title_screen()
    from unittest.mock import patch
    from game.ui import CursesUI

    class FakeScreen:
        def __init__(self, keys):
            self.keys = list(keys)
            self.frames = []
            self.current = []

        def erase(self):
            self.current = []

        def getmaxyx(self):
            return (30, 80)

        def addstr(self, y, x, text, attr=0):
            self.current.append((y, x, text))

        def refresh(self):
            self.frames.append(list(self.current))

        def getch(self):
            return self.keys.pop(0)

    # Press 'v' len(TITLE_BANNERS) times to cycle through all banners, then 'V' once, then 'i' to start
    keys = [ord("v")] * len(TITLE_BANNERS) + [ord("V"), ord("i")]
    fake_scr = FakeScreen(keys)
    ui = CursesUI.__new__(CursesUI)
    ui.stdscr = fake_scr
    with patch("game.ui.curses.color_pair", return_value=0):
        assert ui.draw_title_screen() is True

    # Extract first banner line drawn in each frame
    first_lines = [frame[0][2] for frame in fake_scr.frames]
    # First N frames should cover all N distinct banners
    assert len(set(first_lines[: len(TITLE_BANNERS)])) == len(TITLE_BANNERS)
    # Frame N wraps back to frame 0, and 'V' steps back to frame N-1
    assert first_lines[len(TITLE_BANNERS)] == first_lines[0]
    assert first_lines[len(TITLE_BANNERS) + 1] == first_lines[len(TITLE_BANNERS) - 1]

    # Verify [d] cycles difficulty (easy -> medium -> hard) and [t] toggles timed mode on title screen
    eng = GameEngine(difficulty="easy", timed_mode=False)
    fake_scr2 = FakeScreen([ord("d"), ord("d"), ord("t"), ord("i")])
    ui2 = CursesUI.__new__(CursesUI)
    ui2.stdscr = fake_scr2
    with patch("game.ui.curses.color_pair", return_value=0):
        assert ui2.draw_title_screen(eng) is True
    assert eng.difficulty == "hard"
    assert eng.timed_mode is True
    print(f"✓ Title banners verified ({len(TITLE_BANNERS)} variations, uniform alignment, d/t selectors & secret v/V cycle)!")


def test_difficulties_medium_and_hard():
    from collections import deque
    from game.levels import DIFFICULTIES, get_all_levels

    def bfs(grid, start):
        seen = {start}
        q = deque([start])
        while q:
            y, x = q.popleft()
            for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < len(grid) and 0 <= nx < len(grid[ny]):
                    if (ny, nx) not in seen and grid[ny][nx] != "#":
                        seen.add((ny, nx))
                        q.append((ny, nx))
        return seen

    # 1. Verify geometry & reachability for all 27 maps (easy/medium/hard x 9)
    for diff in DIFFICULTIES:
        levels = get_all_levels(diff)
        assert len(levels) == 9
        for lvl in levels:
            assert len(lvl.grid) <= 12
            assert all(len(r) == 65 for r in lvl.grid)
            if lvl.metadata.get("hidden_stairs"):
                assert lvl.grid[lvl.stairs_pos[0]][lvl.stairs_pos[1]] == " "
            else:
                assert lvl.grid[lvl.stairs_pos[0]][lvl.stairs_pos[1]] == ">"
            assert lvl.time_limit > 0
            for hint in lvl.hints:
                assert len(hint) <= 55, f"{diff} L{lvl.id} hint too long ({len(hint)}): {hint}"
            if lvl.id == 1:
                assert all("'f'" not in h for h in lvl.hints), "Chapter 1 hints should not reference 'f'"
            if lvl.id != 7:
                reach = bfs(lvl.grid, lvl.player_start)
                assert lvl.stairs_pos in reach, f"{diff} L{lvl.id} stairs unreachable"
                for item_pos in lvl.items:
                    assert item_pos in reach, f"{diff} L{lvl.id} item {item_pos} unreachable"

    # 2. Verify Medium multi-step puzzles
    em = GameEngine(difficulty="medium")
    pm = VimParser()

    # Medium L4: 5 spiders, 4 word-beasts (incl. CRASH), 2 barricade rows (2dd)
    em.load_level(3)
    while "s" in em.grid[1]:
        em.player_pos = (1, em.grid[1].index("s"))
        _send_keys(em, pm, "x")
    em.player_pos = (3, 4)
    _send_keys(em, pm, "4dw")
    assert all(w not in em.grid[3] for w in ("GLITCH", "BUG", "ERROR", "CRASH"))
    em.player_pos = (6, 24)
    _send_keys(em, pm, "2dd")
    assert "B" not in "".join(em.grid)
    _send_keys(em, pm, "jf>")
    assert em.current_level_idx == 4

    # Medium L5: Twin incantation (OPEN + RISE)
    em.grid[4] = em.grid[4].replace("____", "OPEN")
    em._check_triggers()
    assert any(em.level.doors.values()), "Door should stay locked until BOTH words are inscribed"
    em.grid[5] = em.grid[5].replace("____", "RISE")
    em._check_triggers()
    assert not any(em.level.doors.values())

    # Medium L7: 3 KEYs with KEG/KEX decoys
    em.load_level(6)
    pm = VimParser()
    _send_keys(em, pm, "/KEY\n")
    assert len(em.search_matches) == 3
    _send_keys(em, pm, "n")
    _send_keys(em, pm, "n")
    assert not em.level.items
    _send_keys(em, pm, "/>\n")
    assert em.current_level_idx == 7

    # Medium L8: Twin chasm gaps using same yanked BRIDGE_STONE
    em.register_type = "word"
    em.register_content = "BRIDGE_STONE"
    em.player_pos = (5, 18)
    em._handle_put("after", 1)
    assert em.level.metadata["bridge_repaired"] is False
    em.player_pos = (5, 40)
    em._handle_put("after", 1)
    assert em.level.metadata["bridge_repaired"] is True

    # Medium L9: Twin global substitute (darkness->light, shadow->dawn)
    em.load_level(8)
    em.execute_action(ParsedAction(ActionType.COMMAND, argument="%s/darkness/light/g"), Mode.NORMAL)
    assert em.level.metadata["curse_banished"] is False
    em.execute_action(ParsedAction(ActionType.COMMAND, argument="%s/shadow/dawn/g"), Mode.NORMAL)
    assert em.level.metadata["curse_banished"] is True

    # 3. Verify Hard multi-step puzzles
    eh = GameEngine(difficulty="hard")
    ph = VimParser()

    # Hard L4: 6 spiders across 2 lanes, 5 word-beasts (incl. LEAK), 3dd triple barricade
    eh.load_level(3)
    for row_idx in (1, 2):
        while "s" in eh.grid[row_idx]:
            eh.player_pos = (row_idx, eh.grid[row_idx].index("s"))
            _send_keys(eh, ph, "x")
    eh.player_pos = (3, 4)
    _send_keys(eh, ph, "5dw")
    assert all(w not in eh.grid[3] for w in ("GLITCH", "BUG", "ERROR", "CRASH", "LEAK"))
    eh.player_pos = (5, 24)
    _send_keys(eh, ph, "3dd")
    assert "B" not in "".join(eh.grid)
    _send_keys(eh, ph, "jf>")
    assert eh.current_level_idx == 4

    # Hard L6: 3 runes + 2 Stars
    eh.load_level(5)
    eh.grid[3] = eh.grid[3].replace("[c10sed]", "[opened]")
    eh.grid[4] = eh.grid[4].replace("[l0cked]", "[unlock]")
    eh.grid[5] = eh.grid[5].replace("[f0rge]", "[forge]")
    eh._check_triggers()
    assert not any(eh.level.doors.values())

    # Hard L7: 4 KEYs with decoys + center sanctum '>'
    eh.load_level(6)
    ph = VimParser()
    _send_keys(eh, ph, "/KEY\n")
    assert len(eh.search_matches) == 4
    _send_keys(eh, ph, "nnn")
    assert not eh.level.items
    _send_keys(eh, ph, "/>\n")
    assert eh.current_level_idx == 7

    # Hard L8: Two distinct quarry stones (NORTH_ARCH & SOUTH_ARCH)
    eh.register_type = "word"
    eh.register_content = "NORTH_ARCH"
    eh.player_pos = (5, 18)
    eh._handle_put("after", 1)
    assert eh.level.metadata["bridge_repaired"] is False
    eh.register_content = "SOUTH_ARCH"
    eh.player_pos = (5, 42)
    eh._handle_put("after", 1)
    assert eh.level.metadata["bridge_repaired"] is True

    # Hard L9: Triple global substitute + :w -> Victory!
    with tempfile.TemporaryDirectory() as tmpdir:
        eh.save_path = os.path.join(tmpdir, "savegame.json")
        eh.load_level(8)
        eh.execute_action(ParsedAction(ActionType.COMMAND, argument="%s/darkness/light/g"), Mode.NORMAL)
        eh.execute_action(ParsedAction(ActionType.COMMAND, argument="%s/despair/hope/g"), Mode.NORMAL)
        assert eh.level.metadata["curse_banished"] is False
        eh.execute_action(ParsedAction(ActionType.COMMAND, argument="%s/corrupts/guides/g"), Mode.NORMAL)
        assert eh.level.metadata["curse_banished"] is True
        eh.execute_action(ParsedAction(ActionType.COMMAND, argument="w"), Mode.NORMAL)
        eh.player_pos = eh.level.stairs_pos
        eh._check_triggers()
        assert eh.game_won is True
    print("✓ Medium & Hard difficulty levels (all 27 maps & multi-step puzzles) passed!")


def test_timed_mode():
    e = GameEngine(difficulty="medium", timed_mode=True)
    assert e.timed_mode is True
    rem = e.get_time_remaining()
    assert rem is not None and 0 < rem <= e.level.time_limit

    # Collect an item on Floor 1, then simulate timer expiring
    first_item_pos = next(iter(e.level.items.keys()))
    e.player_pos = first_item_pos
    e._check_triggers()
    assert len(e.inventory) == 1

    # Help modal pauses the timer cleanly
    e.set_help_modal(True)
    paused_rem = e.get_time_remaining()
    assert e.check_timer() is False
    e.set_help_modal(False)
    assert e.get_time_remaining() <= paused_rem + 0.05

    # Simulate timeout expiration
    e.level_start_time -= e.time_limit + 5.0
    assert e.check_timer() is True
    assert e.time_expired is True
    assert e.timeouts == 1

    # Retry current level restores floor state, inventory, and fresh timer
    e.retry_current_level()
    assert e.time_expired is False
    assert len(e.inventory) == 0
    assert e.get_time_remaining() > e.level.time_limit - 2.0

    # Restart full run resets back to Chapter I
    e.load_level(4)
    assert e.current_level_idx == 4
    e.restart_game()
    assert e.current_level_idx == 0
    assert e.timeouts == 0
    print("✓ Timed Mode countdown, help pause, timeout defeat, and retry/restart passed!")


if __name__ == "__main__":
    test_title_banners()
    test_level_1()
    test_level_2()
    test_level_3()
    test_level_4()
    test_level_5()
    test_level_6()
    test_level_7()
    test_level_8()
    test_level_9()
    test_difficulties_medium_and_hard()
    test_timed_mode()
    print("\n🎉 ALL 9 CHAPTERS, 3 DIFFICULTIES & TIMED MODE VERIFIED SUCCESSFULLY!")
