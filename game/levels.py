"""
Levels and Dungeon World Definitions for VIM-CRAWLER.
Contains maps, quests, lore, puzzle states, difficulty variants (easy/medium/hard),
time limits for Timed Mode, and objectives for each chapter.
"""

from dataclasses import dataclass, field
from typing import List, Tuple, Dict, Any

DIFFICULTIES = ("easy", "medium", "hard")


@dataclass
class Level:
    id: int
    title: str
    subtitle: str
    lore: str
    objectives: List[str]
    allowed_commands: List[str]
    grid: List[str]
    player_start: Tuple[int, int]
    stairs_pos: Tuple[int, int]
    hints: List[str]
    time_limit: int = 60
    # Puzzle tracking
    doors: Dict[Tuple[int, int], bool] = field(default_factory=dict)  # (y, x): is_locked
    enemies: Dict[Tuple[int, int], str] = field(default_factory=dict)  # (y, x): type
    items: Dict[Tuple[int, int], str] = field(default_factory=dict)    # (y, x): name
    tablets: Dict[Tuple[int, int], Dict[str, Any]] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)


def _pad_grid(rows: List[str], width: int = 65) -> List[str]:
    """Ensure every row in a map has exact width (for safety during authoring)."""
    padded = []
    for row in rows:
        if len(row) != width:
            raise ValueError(f"Map row width mismatch: expected {width}, got {len(row)}: {row!r}")
        padded.append(row)
    return padded


def _build_level_1(difficulty: str) -> Level:
    if difficulty == "medium":
        l1_map = _pad_grid([
            "#################################################################",
            "# @.........#.................#...............#.................#",
            "#   #####   #   ###########   #   #########   #   ###########   #",
            "#   #   #   #   #         #   #   #       #   #   #         #   #",
            "#   #   #   #   #    *    #   #   #   #   #   #   #    *    #   #",
            "#   #   #                 #       #   #   #                 #   #",
            "#   #   #########   #######   #####   #   #########   #######   #",
            "#   #               #                 #               #         #",
            "#   #################                 #################     >   #",
            "#################################################################",
        ])
        player_start = (1, 2)
        stairs_pos = (8, 60)
        items = {(4, 21): "Home Row Scroll", (4, 55): "Crypt Seal"}
        objectives = [
            "Move using 'h' (left), 'j' (down), 'k' (up), and 'l' (right).",
            "Navigate the winding corridors and collect BOTH scrolls [*].",
            "Descend the ancient stone stairway [>] in the southeast corner.",
            "BONUS: Never touch an arrow key!",
        ]
        time_limit = 55
    elif difficulty == "hard":
        l1_map = _pad_grid([
            "#################################################################",
            "# @.....#.............#...............#...................#  *  #",
            "# ##### # ########### # ############# # ################# # ### #",
            "# #   # # #         # # #           # # #               # #   # #",
            "# # # # # # ####### # # # ######### # # # ############# # ### # #",
            "# # # #   # #  *  # #   # #       # # # # #           # #   # # #",
            "# # # ##### # ### # ##### # ##### # # # # # ######### # ### # # #",
            "# # #       #   # #       # #   # #   # # # #       # # #   # # #",
            "# # ########### # ######### # # # ##### # # # ##### # # # ### # #",
            "# #             #           # #         #   #     #   # #     > #",
            "#################################################################",
        ])
        player_start = (1, 2)
        stairs_pos = (9, 62)
        items = {(5, 15): "Home Row Scroll", (1, 61): "Grand Crypt Seal"}
        objectives = [
            "Move using 'h' (left), 'j' (down), 'k' (up), and 'l' (right).",
            "Conquer the switchback labyrinth and retrieve BOTH relics [*].",
            "Reach the deep exit stairway [>] at the far bottom right.",
            "BONUS: Never touch an arrow key!",
        ]
        time_limit = 50
    else:
        l1_map = _pad_grid([
            "#################################################################",
            "#                                                               #",
            "#   @..........#                     #......................>   #",
            "#              #                     #                          #",
            "#              #.....#         #.....#                          #",
            "#                    #         #                                #",
            "#                    #....*....#                                #",
            "#                                                               #",
            "#                                                               #",
            "#################################################################",
        ])
        player_start = (2, 4)
        stairs_pos = (2, 60)
        items = {(6, 26): "Home Row Scroll"}
        objectives = [
            "Move using 'h' (left), 'j' (down), 'k' (up), and 'l' (right).",
            "Collect the Home Row Scroll [*] at the center altar.",
            "Descend the ancient stone stairway [>] to the deeper chambers.",
            "BONUS: Never touch an arrow key!",
        ]
        time_limit = 60

    return Level(
        id=1,
        title="Chapter I: The Curse of the Arrow Keys",
        subtitle="The Home Row Awakening",
        lore=(
            "You awaken in the damp subterranean Crypt of Vi.\n"
            "A mystical ward forbids the use of arrow keys — any attempt to reach\n"
            "for them sends a static shock through your fingers!\n"
            "Legend tells that true masters conquer the world without ever lifting\n"
            "their hands from the sacred Home Row."
        ),
        objectives=objectives,
        allowed_commands=["h (left)", "j (down)", "k (up)", "l (right)", ":q (quit)", ":help"],
        grid=l1_map,
        player_start=player_start,
        stairs_pos=stairs_pos,
        items=items,
        doors={},
        time_limit=time_limit,
        hints=[
            "Rest right index on 'j', middle on 'k', ring on 'l'.",
            "Reach left from 'j' with your index finger for 'h'.",
            "'j' dips DOWN like a hook; 'k' kicks UP.",
        ],
    )


def _build_level_2(difficulty: str) -> Level:
    if difficulty == "medium":
        l2_map = _pad_grid([
            "#################################################################",
            "#   LEAP THE TWO-TIER ABYSS WITH w, b, e & COLLECT THE RUNE [*] #",
            "#                                                               #",
            "#   [BEG]    [LEAP]    [SWIFT]    [OVER]    [CHASM]             #",
            "#   #################################################           #",
            "#   *    [BACK]    [STEP]    [RUNE]    [STONE]    [PILLAR]      #",
            "#           #################################################   #",
            "#   [END]    [BRIDGE]    [GLIDE]    [ACROSS]    [EXIT]     >    #",
            "#                                                               #",
            "#################################################################",
        ])
        player_start = (3, 4)
        stairs_pos = (7, 59)
        items = {(5, 4): "Void Rune"}
        objectives = [
            "Press 'w' to leap forward and 'b' to leap backward across tiers.",
            "Collect the Void Rune [*] on the middle tier using 'b'!",
            "Use 'w' and 'e' to traverse the bottom tier to the stairway [>].",
        ]
        time_limit = 50
    elif difficulty == "hard":
        l2_map = _pad_grid([
            "#################################################################",
            "#   [START]  [ALPHA]  [BETA]  [GAMMA]  [DELTA]  [OMEGA]         #",
            "#   #####################################################       #",
            "#   *   [ECHO]   [DRIFT]   [SPARK]   [PULSE]   [SHADOW]         #",
            "#       #####################################################   #",
            "#   [VOID]   [ABYSS]   [CHASM]   [RIFT]   [WARD]   [NEXUS]  *   #",
            "#   #####################################################       #",
            "#   >   [RETURN]  [BACK]  [REVERSE]  [RETREAT]  [SUMMIT]        #",
            "#                                                               #",
            "#################################################################",
        ])
        player_start = (1, 4)
        stairs_pos = (7, 4)
        items = {(3, 4): "North Void Rune", (5, 60): "South Void Rune"}
        objectives = [
            "Leap across all 4 stone tiers with 'w', 'b', and 'e'.",
            "Collect BOTH Void Runes [*] hidden at opposite ledges.",
            "Use 'b' on the bottom tier to leap backward to the stairs [>].",
        ]
        time_limit = 45
    else:
        l2_map = _pad_grid([
            "#################################################################",
            "#                                                               #",
            "#   JUMP FROM STONE TO STONE USING WORD MOTIONS: w, b, e        #",
            "#   [BEG]     [LEAP]     [SWIFT]     [OVER]     [VOID]     >    #",
            "#                                                               #",
            "#   [RUNE]    [CHASM]    [BRIDGE]    [STONE]    [EXIT]          #",
            "#                                                               #",
            "#################################################################",
        ])
        player_start = (3, 4)
        stairs_pos = (3, 59)
        items = {}
        objectives = [
            "Press 'w' to leap forward to the start of the next word.",
            "Press 'b' to leap backward to the previous word.",
            "Press 'e' to leap forward to the end of the current word.",
            "Reach the exit stairway [>] on the eastern ledge.",
        ]
        time_limit = 50

    return Level(
        id=2,
        title="Chapter II: The Void of Words",
        subtitle="Leaps of Thought and Word Traversal",
        lore=(
            "You stand before the Great Abyss of Inefficiency.\n"
            "Stepping one letter at a time through empty space will cause you to plummet!\n"
            "Ancient stone plinths inscribed with words float above the bottomless dark.\n"
            "Use word-motions to leap effortlessly from stone to stone."
        ),
        objectives=objectives,
        allowed_commands=["w (next word)", "b (back word)", "e (end of word)", "h, j, k, l"],
        grid=l2_map,
        player_start=player_start,
        stairs_pos=stairs_pos,
        items=items,
        doors={},
        time_limit=time_limit,
        hints=[
            "'w' leaps forward to the start of the next word.",
            "'b' leaps back to the start of the previous word.",
            "'e' lands on the last letter of a word.",
        ],
    )


def _build_level_3(difficulty: str) -> Level:
    if difficulty == "medium":
        l3_map = _pad_grid([
            "#################################################################",
            "#@.............................................................*#",
            "############################################################    #",
            "#*..............................................................#",
            "#    ############################################################",
            "#...............................................................#",
            "############################################################    #",
            "#>..............................................................#",
            "#################################################################",
        ])
        player_start = (1, 1)
        stairs_pos = (7, 1)
        items = {(1, 63): "Eastern Star Gem", (3, 1): "Western Star Gem"}
        objectives = [
            "Use '$' to zip across the top hall and grab the first Star Gem [*].",
            "Drop down (2j) and use '0' to grab the second Star Gem [*].",
            "Zig-zag through the remaining corridors with '$', '0', and counts.",
            "Reach the stairway [>] on the bottom corridor.",
        ]
        time_limit = 45
    elif difficulty == "hard":
        l3_map = _pad_grid([
            "#################################################################",
            "#@.............................................................*#",
            "############################################################    #",
            "#*..............................................................#",
            "#    ############################################################",
            "#..............................................................*#",
            "############################################################    #",
            "#...............................................................#",
            "############################       ##############################",
            "#>..............................................................#",
            "#################################################################",
        ])
        player_start = (1, 1)
        stairs_pos = (9, 1)
        items = {
            (1, 63): "Alpha Star Gem",
            (3, 1): "Beta Star Gem",
            (5, 63): "Gamma Star Gem",
        }
        objectives = [
            "Zip through 4 switchback corridors with '$', '0', and multipliers.",
            "Collect all THREE Star Gems [*] at opposite ends of the hall.",
            "Use a count (e.g. '30h' then '2j') to pass the center doorway.",
            "Snap with '0' to reach the stairway [>] at the bottom left.",
        ]
        time_limit = 45
    else:
        l3_map = _pad_grid([
            "#################################################################",
            "#                                                               #",
            "#  @...........................................................*#",
            "#                                                               #",
            "#  #                                                         #  #",
            "#  #.........................................................#  #",
            "#                                                               #",
            "#>...........................................................#  #",
            "#                                                               #",
            "#################################################################",
        ])
        player_start = (2, 3)
        stairs_pos = (7, 1)
        items = {(2, 63): "Star Gem"}
        objectives = [
            "Use '$' to teleport straight onto the Star Gem [*] at corridor end.",
            "Use '0' to snap instantly back to the start of a corridor.",
            "Use numeric multipliers (e.g., '5j', '25l') to cross the lower hall.",
            "Reach the stairway [>] on the bottom tier.",
        ]
        time_limit = 50

    return Level(
        id=3,
        title="Chapter III: Boundaries & Multipliers",
        subtitle="The Long Hallways of Velocity",
        lore=(
            "These vast ceremonial corridors were built for speed.\n"
            "Dart traps line the walls — spending more than a few strokes in any hall\n"
            "triggers the pressure plates!\n"
            "Master the line boundary spells '0' and '$', and invoke numeric multipliers\n"
            "like '5j' or '10l' to cross massive distances in a single keystroke."
        ),
        objectives=objectives,
        allowed_commands=["0 (start of line)", "$ (end of line)", "^ (first non-blank)", "[count]motion (e.g. 5j, 10l)"],
        grid=l3_map,
        player_start=player_start,
        stairs_pos=stairs_pos,
        items=items,
        doors={},
        time_limit=time_limit,
        hints=[
            "'$' (Shift+4) zips straight to the end of the line.",
            "'0' snaps to line start; '^' hits first non-space.",
            "Prefix a count: '5j' moves down 5 rows at once!",
        ],
    )


def _build_level_4(difficulty: str) -> Level:
    if difficulty == "medium":
        l4_map = _pad_grid([
            "#################################################################",
            "#   @....s......s......s......s......s.......................   #",
            "#                                                               #",
            "#   [GLITCH]     [BUG]     [ERROR]     [CRASH]                  #",
            "#                                                               #",
            "######################                   ########################",
            "######################  BBBBBBBBBBBBBBB  ########################",
            "######################  BBBBBBBBBBBBBBB  ########################",
            "######################                   ########################",
            "#                                                          >    #",
            "#################################################################",
        ])
        player_start = (1, 4)
        stairs_pos = (9, 59)
        enemies = {
            (1, 9): "s",
            (1, 16): "s",
            (1, 23): "s",
            (1, 30): "s",
            (1, 37): "s",
            (3, 4): "GLITCH",
            (3, 17): "BUG",
            (3, 27): "ERROR",
            (3, 39): "CRASH",
        }
        word_beasts = ["GLITCH", "BUG", "ERROR", "CRASH"]
        objectives = [
            "Use 'x' to squash all FIVE spider bugs 's'.",
            "Use 'dw' to banish [GLITCH], [BUG], [ERROR], and [CRASH].",
            "Use 'dd' (or '2dd'!) to cleave BOTH barricade rows of 'B's.",
            "Proceed through the cleared passage to the stairs [>].",
        ]
        time_limit = 70
    elif difficulty == "hard":
        l4_map = _pad_grid([
            "#################################################################",
            "#   @....s.........s.........s...............................   #",
            "#   ..........s.........s.........s..........................   #",
            "#   [GLITCH]   [BUG]   [ERROR]   [CRASH]   [LEAK]               #",
            "######################                   ########################",
            "######################  BBBBBBBBBBBBBBB  ########################",
            "######################  BBBBBBBBBBBBBBB  ########################",
            "######################  BBBBBBBBBBBBBBB  ########################",
            "######################                   ########################",
            "#                                                          >    #",
            "#################################################################",
        ])
        player_start = (1, 4)
        stairs_pos = (9, 59)
        enemies = {
            (1, 9): "s",
            (1, 19): "s",
            (1, 29): "s",
            (2, 14): "s",
            (2, 24): "s",
            (2, 34): "s",
            (3, 4): "GLITCH",
            (3, 15): "BUG",
            (3, 23): "ERROR",
            (3, 33): "CRASH",
            (3, 43): "LEAK",
        }
        word_beasts = ["GLITCH", "BUG", "ERROR", "CRASH", "LEAK"]
        objectives = [
            "Use 'x' to squash all SIX spider bugs 's' across two lanes.",
            "Use 'dw' to banish all FIVE word-beasts ([GLITCH]..[LEAK]).",
            "Use '3dd' (or 'dd' x3) to cleave the TRIPLE barricade of 'B's.",
            "Descend through the cleared passage to the stairs [>].",
        ]
        time_limit = 65
    else:
        l4_map = _pad_grid([
            "#################################################################",
            "#                                                               #",
            "#   @.....s.......s.......s..................................   #",
            "#                                                               #",
            "#   [GLITCH]          [BUG]          [ERROR]                    #",
            "#                                                               #",
            "######################                   ########################",
            "######################  BBBBBBBBBBBBBBB  ########################",
            "######################                   ########################",
            "#                                                          >    #",
            "#################################################################",
        ])
        player_start = (2, 4)
        stairs_pos = (9, 59)
        enemies = {
            (2, 10): "s",
            (2, 18): "s",
            (2, 26): "s",
            (4, 4): "GLITCH",
            (4, 22): "BUG",
            (4, 37): "ERROR",
        }
        word_beasts = ["GLITCH", "BUG", "ERROR"]
        objectives = [
            "Use 'x' to squash the three pesky spider bugs 's'.",
            "Use 'dw' to banish the [GLITCH], [BUG], and [ERROR] beasts.",
            "Use 'dd' to slice through the thick wall of barricades 'BBBBBBBBBBBBBBB'.",
            "If you make a mistake, press 'u' to rewind time!",
            "Proceed through the cleared passage to the stairs [>].",
        ]
        time_limit = 75

    return Level(
        id=4,
        title="Chapter IV: The Blade of Deletion",
        subtitle="Combat, Cleansing, and the Sacred Undo",
        lore=(
            "Vile corruptions infect this forgotten archive!\n"
            "Pesky code bugs 's' scurry along the floor, monstrous word-beasts\n"
            "[GLITCH] block the passages, and a thick barricade of brambles 'B'\n"
            "seals the exit vault.\n"
            "Draw the Vim Blade: eliminate single vermin with 'x', banish whole words\n"
            "with 'dw', and cleave down entire rows of barricades with 'dd'!\n"
            "And fear not mistakes: the time-bending spell 'u' (Undo) heals any regret."
        ),
        objectives=objectives,
        allowed_commands=["x (delete char)", "dw (delete word)", "dd (delete line)", "u (undo)", "h, j, k, l, w, b, 0, $"],
        grid=l4_map,
        player_start=player_start,
        stairs_pos=stairs_pos,
        items={},
        doors={},
        enemies=enemies,
        metadata={"word_beasts": word_beasts},
        time_limit=time_limit,
        hints=[
            "'x' deletes the character under your cursor.",
            "'dw' deletes from cursor to the next word.",
            "'dd' deletes the whole line (try '2dd' or '3dd').",
            "'u' rewinds your last edit if you slip up.",
        ],
    )


def _build_level_5(difficulty: str) -> Level:
    if difficulty == "medium":
        l5_map = _pad_grid([
            "#################################################################",
            "#   @                                                           #",
            "#   Twin Incantation Tablets:                                   #",
            "#   =========================================                   #",
            "#   const GATE_KEY  = \"____\";                                   #",
            "#   const RUNE_SEAL = \"____\";                                   #",
            "#   =========================================                   #",
            "#                                       #########################",
            "#   Door of Truth:                      +                       #",
            "#                                       #########################",
            "#################################################################",
        ])
        player_start = (1, 4)
        stairs_pos = (8, 59)
        doors = {(8, 40): True}
        metadata = {
            "required_words": [{"line": 4, "word": "OPEN"}, {"line": 5, "word": "RISE"}],
            "required_word": "OPEN",
            "target_line": 4,
            "hidden_stairs": True,
        }
        objectives = [
            "Inscribe BOTH spells using 'i'/'cw' and <Esc>:",
            "Line 5: replace ____ with OPEN",
            "Line 6: replace ____ with RISE",
            "Unlock [+] to reveal the stairs [>] and descend.",
        ]
        time_limit = 75
    elif difficulty == "hard":
        l5_map = _pad_grid([
            "#################################################################",
            "#   @                                                           #",
            "#   Tri-Seal Runic Terminal:                                    #",
            "#   ===============================================             #",
            "#   const FIRST_SEAL = \"______\";                                #",
            "#   const FINAL_WORD = \"______\";                                #",
            "#   ===============================================             #",
            "#                                 ###############################",
            "#   Outer Gate:                   +         +                   #",
            "#                                 ###############################",
            "#################################################################",
        ])
        player_start = (1, 4)
        stairs_pos = (8, 59)
        doors = {(8, 34): True, (8, 44): True}
        metadata = {
            "required_words": [{"line": 4, "word": "ESCAPE"}, {"line": 5, "word": "NORMAL"}],
            "required_word": "ESCAPE",
            "target_line": 4,
            "hidden_stairs": True,
        }
        objectives = [
            "Inscribe BOTH master passwords using Insert mode ('i'/'cw') + <Esc>:",
            "Line 5: replace ______ with ESCAPE",
            "Line 6: replace ______ with NORMAL",
            "Unlock BOTH gates [+] to reveal the stairs [>].",
        ]
        time_limit = 70
    else:
        l5_map = _pad_grid([
            "#################################################################",
            "#                                                               #",
            "#   @                                                           #",
            "#   Ancient Incantation Tablet:                                 #",
            "#   =========================================                   #",
            "#   const SPELL_OF_PASSAGE = \"______\";                          #",
            "#   =========================================                   #",
            "#                                                               #",
            "#   Door of Truth: [+]                                          #",
            "#                                                               #",
            "#################################################################",
        ])
        player_start = (2, 4)
        stairs_pos = (8, 59)
        doors = {(8, 20): True}
        metadata = {
            "required_words": [{"line": 5, "word": "OPEN"}],
            "required_word": "OPEN",
            "target_line": 5,
            "hidden_stairs": True,
        }
        objectives = [
            "Navigate to: const SPELL_OF_PASSAGE = \"______\";",
            "Place cursor on '______' and type 'cwOPEN' then <Esc>.",
            "Or press 'i' to insert OPEN, then <Esc> for Normal mode.",
            "Unlock [+] to reveal the stairs [>] and descend.",
        ]
        time_limit = 75

    return Level(
        id=5,
        title="Chapter V: The Inscription Chamber",
        subtitle="The Modal Shift: Insert and Escape",
        lore=(
            "You enter a glowing sanctuary crowned by an ancient runic terminal.\n"
            "Before you stands the Door of Truth [+], sealed by an unfinished spell.\n"
            "In Normal mode, typing keys triggers commands — but to write runes,\n"
            "you must enter INSERT mode using 'i', type the password, and press\n"
            "<Esc> to return to Normal mode and crystallize your creation!"
        ),
        objectives=objectives,
        allowed_commands=["i (insert)", "a (append)", "cw (change word)", "<Esc> (normal mode)", "u (undo)"],
        grid=l5_map,
        player_start=player_start,
        stairs_pos=stairs_pos,
        items={},
        doors=doors,
        metadata=metadata,
        time_limit=time_limit,
        hints=[
            "'i' enters INSERT mode (status bar: -- INSERT --).",
            "'cw' on '____' deletes it and enters INSERT mode.",
            "Always press <Esc> to return to NORMAL mode!",
        ],
    )


def _build_level_6(difficulty: str) -> Level:
    if difficulty == "medium":
        l6_map = _pad_grid([
            "#################################################################",
            "#   @....A.....B.....C.....D.....E.....F.....G.....H.....*      #",
            "#   *....Z.....Y.....X.....W.....V.....U.....T.....S.....       #",
            "#                                                               #",
            "#   Lock Rune 1: [closed]     (Transform into: [opened])        #",
            "#   Lock Rune 2: [sealed]     (Transform into: [unlock])        #",
            "#                                                               #",
            "#                                      ##########################",
            "#   Vault Gate:                        +                        #",
            "#                                      ##########################",
            "#################################################################",
        ])
        player_start = (1, 4)
        stairs_pos = (8, 59)
        items = {(1, 57): "Dawn Star", (2, 4): "Dusk Star"}
        doors = {(8, 39): True}
        metadata = {
            "required_runes": [{"line": 4, "rune": "[opened]"}, {"line": 5, "rune": "[unlock]"}],
            "required_rune": "opened",
            "target_line": 4,
            "hidden_stairs": True,
        }
        objectives = [
            "Snipe BOTH Stars [*] using 'f*' forward and 'F*' backward.",
            "Transmute [closed] -> [opened] and [sealed] -> [unlock].",
            "Use 'r{char}' or 'cw' + <Esc> to rewrite the lock runes.",
            "Unlock [+] to reveal the stairs [>] and descend.",
        ]
        time_limit = 75
    elif difficulty == "hard":
        l6_map = _pad_grid([
            "#################################################################",
            "#   @..A..B..C..D..E..F..G..H..J..K..L..M..N..P..Q..R..*        #",
            "#   *..Z..Y..X..W..V..U..T..S..R..Q..P..N..M..L..K..J..         #",
            "#   Lock Rune 1: [c10sed]     (Transform into: [opened])        #",
            "#   Lock Rune 2: [l0cked]     (Transform into: [unlock])        #",
            "#   Lock Rune 3: [f0rge]      (Transform into: [forge])         #",
            "#                                                               #",
            "#                                 ###############################",
            "#   Vault Gates:                  +         +                   #",
            "#                                 ###############################",
            "#################################################################",
        ])
        player_start = (1, 4)
        stairs_pos = (8, 59)
        items = {(1, 55): "Solar Star", (2, 4): "Lunar Star"}
        doors = {(8, 34): True, (8, 44): True}
        metadata = {
            "required_runes": [
                {"line": 3, "rune": "[opened]"},
                {"line": 4, "rune": "[unlock]"},
                {"line": 5, "rune": "[forge]"},
            ],
            "required_rune": "opened",
            "target_line": 3,
            "hidden_stairs": True,
        }
        objectives = [
            "Snipe BOTH Stars [*] with 'f*' and 'F*'.",
            "Fix ALL 3 runes: [opened], [unlock], and [forge] (great for 'r'!).",
            "Unlock BOTH gates [+] to reveal the stairs [>] and descend.",
        ]
        time_limit = 70
    else:
        l6_map = _pad_grid([
            "#################################################################",
            "#                                                               #",
            "#   @.......A.......B.......C.......D.......E.......F.......*   #",
            "#                                                               #",
            "#   Corrupted Lock Rune: [closed]                               #",
            "#   (Must transform into: [opened])                             #",
            "#                                                               #",
            "#   Vault Door: [+]                                             #",
            "#                                                               #",
            "#################################################################",
        ])
        player_start = (2, 4)
        stairs_pos = (7, 59)
        items = {(2, 60): "Star"}
        doors = {(7, 17): True}
        metadata = {
            "required_runes": [{"line": 4, "rune": "[opened]"}],
            "required_rune": "opened",
            "target_line": 4,
            "hidden_stairs": True,
        }
        objectives = [
            "Use 'fA', 'fB'... or 'f*' to jump straight to the Star [*].",
            "Move down to '[closed]' and change it to '[opened]'.",
            "Try 'cwopened' then <Esc> (or 'r' char-by-char).",
            "Unlock [+] to reveal the stairs [>] and descend.",
        ]
        time_limit = 75

    return Level(
        id=6,
        title="Chapter VI: Chamber of Transmutation",
        subtitle="Precision Sniping with 'f' and Inline Edits",
        lore=(
            "A labyrinth of magnetic pillars stretches across the chamber floor.\n"
            "Walking one tile at a time is painfully slow. Use 'f{char}' to instantly\n"
            "leap across the room to any character on the line!\n"
            "Below, encrypted lock runes guard the vault.\n"
            "Use 'r{char}' or inline edits to transmute them and release the lock."
        ),
        objectives=objectives,
        allowed_commands=["f{char} (find forward)", "F{char} (find back)", "t{char} (till char)", "r{char} (replace)", "cw (change word)"],
        grid=l6_map,
        player_start=player_start,
        stairs_pos=stairs_pos,
        items=items,
        doors=doors,
        metadata=metadata,
        time_limit=time_limit,
        hints=[
            "'f*' jumps forward to '*'; 'F*' jumps backward.",
            "'t{c}' stops one tile BEFORE '{c}' on the line.",
            "'r{c}' swaps one char without entering INSERT mode.",
            "'cw' on a rune word lets you retype it cleanly.",
        ],
    )


def _build_level_7(difficulty: str) -> Level:
    if difficulty == "medium":
        l7_map = _pad_grid([
            "#################################################################",
            "# @ # KEG #     #     # KEY #     # KEX #     #     #       #   #",
            "# # # ### # ### # ### # ### # ### # ### # ### # ### # ##### # # #",
            "#   #     # #   #   # #     #   # #     #   # # KEG # #   # # # #",
            "# ######### # ##### # ######### # ######### # ####### # # # # # #",
            "# # KEY   # #     # # KEX     # #         # #       # # # # # # #",
            "# # ##### # ##### # # ####### # # ####### # # ##### # # # # # # #",
            "# #     # #     # # #       # # #     KEY # #     # #   # #   # #",
            "# ####### ####### # ####### # ############# ##### # ##### ##### #",
            "#                                                              >#",
            "#################################################################",
        ])
        player_start = (1, 2)
        stairs_pos = (9, 63)
        items = {
            (1, 24): "Gold Key A",
            (5, 4): "Gold Key B",
            (7, 38): "Gold Key C",
        }
        objectives = [
            "Type '/KEY' and press <Enter> to bypass the KEG/KEX decoys.",
            "Press 'n' / 'N' to collect ALL THREE golden KEYs.",
            "Search for '/>' to teleport to the exit stairway [>].",
        ]
        time_limit = 55
    elif difficulty == "hard":
        l7_map = _pad_grid([
            "#################################################################",
            "# @ # KEX #     # KAY #     # KEY #     # KEG #     #     # KRY #",
            "# # # ### # ### # ### # ### # ### # ### # ### # ### # ### # ### #",
            "#   # #   # KEG #   # #   # #     #   # # KEY #   # # KEX #   # #",
            "# ### # ####### ### # ### # ######### # ####### ### # ####### # #",
            "# KEY # #     #   # # KRY # #   >   # #       #   # #       # # #",
            "# ### # # ### ### # # ### # # ##### # # ##### ### # # ##### # # #",
            "#   # # # # KEX # # #   # # #     # # # # KAY   # # # # KEY # # #",
            "# # # # # ##### # # ### # # ##### # # # ####### # # # ##### # # #",
            "# #   # #       # #     # #       # # #         #   #       #   #",
            "#################################################################",
        ])
        player_start = (1, 2)
        stairs_pos = (5, 32)
        items = {
            (1, 30): "Gold Key A",
            (3, 42): "Gold Key B",
            (5, 2): "Gold Key C",
            (7, 56): "Gold Key D",
        }
        objectives = [
            "Type '/KEY' (or '?KEY') to pierce the decoy-filled catacombs.",
            "Press 'n' / 'N' to claim ALL FOUR hidden golden KEYs.",
            "Cast '/>' to warp into the sealed center sanctum [>].",
        ]
        time_limit = 50
    else:
        l7_map = _pad_grid([
            "#################################################################",
            "# @ #         #         #         #         #         #     KEY #",
            "#   # ####### # ####### # ####### # ####### # ####### # ####### #",
            "#   # #     # # #     # # #     # # #     # # #     # # #       #",
            "# ### # ### # ### ### # ### ### # ### ### # ### ### # ### ##### #",
            "#     #   #     #   #     #   #     #   #     #   #     #   KEY #",
            "# ####### ####### ####### ####### ####### ####### ####### #######",
            "#                                                              >#",
            "#################################################################",
        ])
        player_start = (1, 2)
        stairs_pos = (7, 63)
        items = {(1, 60): "Gold Key A", (5, 60): "Gold Key B"}
        objectives = [
            "Type '/KEY' and press <Enter> to search forward for the golden keys.",
            "Press 'n' to cycle to the next key match.",
            "Collect both keys to dispel the barrier.",
            "Search for '/>' or navigate to the exit stairway [>].",
        ]
        time_limit = 60

    return Level(
        id=7,
        title="Chapter VII: The Catacombs of Search",
        subtitle="The Beam of Light: /pattern and n/N",
        lore=(
            "A dense dark maze winds through these catacombs.\n"
            "Hidden in the shadows are ancient KEY runes needed to open the stairway.\n"
            "Wandering aimlessly through every corridor would take forever.\n"
            "Cast the divine Search spell: type '/KEY' and press <Enter>!\n"
            "Your spirit will instantly lock onto the target. Press 'n' to jump to the\n"
            "next match, and 'N' to jump back!"
        ),
        objectives=objectives,
        allowed_commands=["/pattern (search forward)", "?pattern (search back)", "n (next match)", "N (previous match)"],
        grid=l7_map,
        player_start=player_start,
        stairs_pos=stairs_pos,
        items=items,
        doors={},
        metadata={"total_keys": len(items)},
        time_limit=time_limit,
        hints=[
            "Type '/KEY' + <Enter> to jump straight to a KEY.",
            "Use '?KEY' to search backward through the maze.",
            "Press 'n' for next match, 'N' for previous match.",
            "Type '/>' + <Enter> to warp to the exit stairs.",
        ],
    )


def _build_level_8(difficulty: str) -> Level:
    if difficulty == "medium":
        l8_map = _pad_grid([
            "#################################################################",
            "#   @                                                           #",
            "#   Quarry Pedestal: [BRIDGE_STONE]                             #",
            "#                                                               #",
            "#   ===========           ===========           =============   #",
            "#   Pathway     [ GAP 1 ]  Mid Span   [ GAP 2 ]  Gate      >    #",
            "#               [ VOID  ]             [ VOID  ]                 #",
            "#   ===========           ===========           =============   #",
            "#                                                               #",
            "#################################################################",
        ])
        player_start = (1, 4)
        stairs_pos = (5, 59)
        metadata = {
            "bridge_repaired": False,
            "gaps": [
                {"row": 5, "col_min": 14, "col_max": 26, "stone": "BRIDGE_STONE", "repaired": False, "old_text": "[ GAP 1 ]", "new_text": "[ PAVED ]"},
                {"row": 5, "col_min": 36, "col_max": 48, "stone": "BRIDGE_STONE", "repaired": False, "old_text": "[ GAP 2 ]", "new_text": "[ PAVED ]"},
            ],
        }
        objectives = [
            "Yank [BRIDGE_STONE] once from the quarry pedestal using 'yw'.",
            "Move to [ GAP 1 ] and press 'p' to pave the first chasm.",
            "Reuse your register! Move to [ GAP 2 ] and press 'p' again.",
            "Cross both spans to the exit stairs [>].",
        ]
        time_limit = 70
    elif difficulty == "hard":
        l8_map = _pad_grid([
            "#################################################################",
            "#   @                                                           #",
            "#   North Quarry: [NORTH_ARCH]     South Quarry: [SOUTH_ARCH]   #",
            "#                                                               #",
            "#   ===========              ===========              =======   #",
            "#   Path        [NORTH_GAP ]  Mid Isle   [SOUTH_GAP ]   >       #",
            "#               [  ABYSS   ]             [  ABYSS   ]           #",
            "#   ===========              ===========              =======   #",
            "#                                                               #",
            "#################################################################",
        ])
        player_start = (1, 4)
        stairs_pos = (5, 56)
        metadata = {
            "bridge_repaired": False,
            "gaps": [
                {"row": 5, "col_min": 14, "col_max": 29, "stone": "NORTH_ARCH", "repaired": False, "old_text": "[NORTH_GAP ]", "new_text": "[NORTH_PAVD]"},
                {"row": 5, "col_min": 39, "col_max": 54, "stone": "SOUTH_ARCH", "repaired": False, "old_text": "[SOUTH_GAP ]", "new_text": "[SOUTH_PAVD]"},
            ],
        }
        objectives = [
            "Yank [NORTH_ARCH] ('yw') and put ('p') it into [NORTH_GAP ].",
            "Yank [SOUTH_ARCH] ('yw') and put ('p') it into [SOUTH_GAP ].",
            "Cross the twin master arches to the stairs [>].",
        ]
        time_limit = 65
    else:
        l8_map = _pad_grid([
            "#################################################################",
            "#                                                               #",
            "#   @                                                           #",
            "#   Quarry Pedestal: [BRIDGE_STONE]                             #",
            "#                                                               #",
            "#   ====================               ======================   #",
            "#   Walking Pathway     [  GAP OF  ]   Grand Gate of Bram   >   #",
            "#                       [   VOID   ]                            #",
            "#   ====================               ======================   #",
            "#                                                               #",
            "#################################################################",
        ])
        player_start = (2, 4)
        stairs_pos = (6, 60)
        metadata = {
            "bridge_repaired": False,
            "gap_col_start": 24,
            "gap_col_end": 38,
            "bridge_row": 6,
            "gaps": [
                {"row": 6, "col_min": 20, "col_max": 40, "stone": "BRIDGE_STONE", "repaired": False, "old_text": "[  GAP OF  ]", "new_text": "[BRIDGE PAVED]"},
            ],
        }
        objectives = [
            "Navigate to [BRIDGE_STONE] on the quarry pedestal.",
            "Yank the stone into your register using 'yw'.",
            "Move down to the gap on the walking pathway.",
            "Press 'p' to paste the stone into the void and complete the bridge!",
            "Cross the newly forged bridge to the stairs [>].",
        ]
        time_limit = 75

    return Level(
        id=8,
        title="Chapter VIII: The Mason's Arch",
        subtitle="The Power of Yank and Put (Copy & Paste)",
        lore=(
            "A perilous chasm separates you from the Arch-Mage's sanctuary.\n"
            "The pathway is severed by gaping voids.\n"
            "On the Quarry Pedestal lie consecrated stone blueprints.\n"
            "Vim masters do not rebuild what already exists — they Yank and Put!\n"
            "Copy the stone using 'yw' (yank word) or 'yy' (yank line),\n"
            "move to the gap, and cast 'p' (put) to manifest the bridge!"
        ),
        objectives=objectives,
        allowed_commands=["yw (yank word)", "yy (yank line)", "p (put after)", "P (put before)", "u (undo)"],
        grid=l8_map,
        player_start=player_start,
        stairs_pos=stairs_pos,
        items={},
        doors={},
        metadata=metadata,
        time_limit=time_limit,
        hints=[
            "'yw' yanks (copies) the stone word into a register.",
            "'p' puts (pastes) after cursor; 'P' puts before.",
            "Your register persists—paste across multiple gaps!",
        ],
    )


def _build_level_9(difficulty: str) -> Level:
    if difficulty == "medium":
        l9_map = _pad_grid([
            "#################################################################",
            "#   @           THE SANCTUM OF MASTER BRAM                      #",
            "#                                                               #",
            "#   A twin curse shrouds the ancient altar text:                #",
            "#   1: darkness and shadow shroud the ancient halls.            #",
            "#   2: shadow blinds the coder while darkness creeps.           #",
            "#   3: darkness feeds the shadow upon every keystroke.          #",
            "#   4: banish darkness and shadow to awaken the dawn!           #",
            "#                                                               #",
            "#   Save Altar: [&]                                Exit Gate: > #",
            "#################################################################",
        ])
        player_start = (1, 4)
        stairs_pos = (9, 62)
        items = {(9, 17): "Save Stone"}
        metadata = {
            "curse_banished": False,
            "saved_once": False,
            "required_subs": [
                {"old": "darkness", "new": "light", "done": False},
                {"old": "shadow", "new": "dawn", "done": False},
            ],
        }
        objectives = [
            "Cast :%s/darkness/light/g to dispel the darkness.",
            "Cast :%s/shadow/dawn/g to dispel the shadow.",
            "Save your progress by typing ':w' and hitting <Enter>.",
            "Step upon the Exit Gate [>] to achieve total enlightenment!",
        ]
        time_limit = 75
    elif difficulty == "hard":
        l9_map = _pad_grid([
            "#################################################################",
            "#   @           THE SANCTUM OF MASTER BRAM                      #",
            "#   A triple curse binds the altar (darkness/despair/corrupts): #",
            "#   1: darkness corrupts the halls and breeds despair.          #",
            "#   2: despair blinds the coder; darkness corrupts all.         #",
            "#   3: darkness corrupts keystrokes into endless despair.       #",
            "#   4: replace darkness->light, despair->hope, corrupts->guides #",
            "#                                                               #",
            "#   Save Altar: [&]                                Exit Gate: > #",
            "#################################################################",
        ])
        player_start = (1, 4)
        stairs_pos = (8, 62)
        items = {(8, 17): "Save Stone"}
        metadata = {
            "curse_banished": False,
            "saved_once": False,
            "required_subs": [
                {"old": "darkness", "new": "light", "done": False},
                {"old": "despair", "new": "hope", "done": False},
                {"old": "corrupts", "new": "guides", "done": False},
            ],
        }
        objectives = [
            "Cast :%s/darkness/light/g",
            "Cast :%s/despair/hope/g",
            "Cast :%s/corrupts/guides/g",
            "Save with ':w' and step onto the Exit Gate [>]!",
        ]
        time_limit = 70
    else:
        l9_map = _pad_grid([
            "#################################################################",
            "#                                                               #",
            "#   @           THE SANCTUM OF MASTER BRAM                      #",
            "#                                                               #",
            "#   A foul curse shrouds the ancient altar text:                #",
            "#   1: darkness envelops the ancient halls.                     #",
            "#   2: darkness blinds the coder in despair.                    #",
            "#   3: darkness corrupts all keystrokes.                        #",
            "#                                                               #",
            "#   Save Altar: [&]                                Exit Gate: > #",
            "#                                                               #",
            "#################################################################",
        ])
        player_start = (2, 4)
        stairs_pos = (9, 62)
        items = {(9, 17): "Save Stone"}
        metadata = {
            "curse_banished": False,
            "saved_once": False,
            "required_subs": [
                {"old": "darkness", "new": "light", "done": False},
            ],
        }
        objectives = [
            "Invoke Ex mode by typing ':'.",
            "Cast global substitute: :%s/darkness/light/g and hit <Enter>.",
            "Watch the words of darkness transform into blinding radiant light!",
            "Save your progress at the altar [&] by typing ':w'.",
            "Step upon the Exit Gate [>] to achieve total enlightenment!",
        ]
        time_limit = 75

    return Level(
        id=9,
        title="Chapter IX: The Sanctum of Master Bram",
        subtitle="The Ultimate Ritual: Ex Commands & Global Substitute",
        lore=(
            "You stand in the radiant Sanctum of Master Bram Moolenaar.\n"
            "The realm's final trials require commands of the Colon (:) — Ex mode.\n"
            "Lines of curse chant across the ancient altar.\n"
            "Perform the legendary Global Substitute ritual (:%s/old/new/g)\n"
            "to banish all shadow into radiant light!\n"
            "Then record your legend with ':w' and step through the Exit Gate [>]!"
        ),
        objectives=objectives,
        allowed_commands=[":%s/old/new/g (global replace)", ":w (save game)", ":wq (save & quit)", ":help"],
        grid=l9_map,
        player_start=player_start,
        stairs_pos=stairs_pos,
        items=items,
        doors={},
        metadata=metadata,
        time_limit=time_limit,
        hints=[
            "Type ':%s/darkness/light/g' then <Enter>.",
            "'%' = all lines, 's' = substitute, '/g' = global.",
            "Type ':w' + <Enter> to save, then step on '>'.",
        ],
    )


def get_all_levels(difficulty: str = "easy") -> List[Level]:
    diff = difficulty.lower() if isinstance(difficulty, str) else "easy"
    if diff not in DIFFICULTIES:
        diff = "easy"

    return [
        _build_level_1(diff),
        _build_level_2(diff),
        _build_level_3(diff),
        _build_level_4(diff),
        _build_level_5(diff),
        _build_level_6(diff),
        _build_level_7(diff),
        _build_level_8(diff),
        _build_level_9(diff),
    ]
