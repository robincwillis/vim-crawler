# ⚔️ VIM-CRAWLER: The Temple of Modes

> A classic terminal dungeon adventure designed to build real Vim muscle memory through retro roguelike gameplay.

```
██╗  ██╗██╗███╗  ███╗     █████╗█████╗  ████╗ ██╗    ██╗██╗    ██████╗█████╗ 
██║  ██║██║████╗████║    ██╔═══╝██╔═██╗██╔═██╗██║    ██║██║    ██╔═══╝██╔═██╗
██║  ██║██║██╔███╔██║███╗██║    █████╔╝██████║██║ ██╗██║██║    █████╗ █████╔╝
╚██╗██╔╝██║██║╚█╔╝██║╚══╝██║    ██╔═██╗██╔═██║██║██████║██║    ██╔══╝ ██╔═██╗
 ╚███╔╝ ██║██║ ╚╝ ██║    ╚█████╗██║ ██║██║ ██║╚███╔███╔╝██████╗██████╗██║ ██║
  ╚══╝  ╚═╝╚═╝    ╚═╝     ╚════╝╚═╝ ╚═╝╚═╝ ╚═╝ ╚══╝╚══╝ ╚═════╝╚═════╝╚═╝ ╚═╝
```

---

## 📋 Requirements

- **Python 3.8+** (zero third-party dependencies on macOS & Linux — uses the built-in `curses` module)
- **Windows:** install `windows-curses` (`pip install windows-curses`)
- Terminal window at least **80×24**

---

## 🎮 How to Play

Run the game directly from your terminal:

```bash
./play.sh
```

Or invoke it with Python:

```bash
python3 vim_crawler.py
```

On the title screen you can configure your run before entering:
- Press **`d`** to cycle **Difficulty** (`EASY` / `MEDIUM` / `HARD`)
- Press **`t`** to toggle **Timed Mode** (`OFF` / `ON`)
- Press **`ENTER`** or **`i`** to enter the dungeon, or **`q`** to quit

### Command Line Options

| Flag | Description |
|---|---|
| `./play.sh --level <1-9>` (`-l`) | Jump directly to a specific chapter (e.g. `./play.sh -l 4`) |
| `./play.sh --difficulty <easy\|medium\|hard>` (`-d`) | Choose maze & puzzle complexity (default: `easy`) |
| `./play.sh --timed` (`-t`) | Enable Timed Mode — beat each chamber before the clock hits `00:00` |
| `./play.sh --load` | Resume your saved game from `savegame.json` |
| `./play.sh --no-intro` | Skip the ASCII title screen |

---

## 🔥 Difficulty Levels & Timed Mode

- **Difficulty (`easy`, `medium`, `hard`)**: Every difficulty teaches the exact same Vim commands while scaling up the mazes and multi-step puzzles across all 9 chapters (27 handcrafted maps total) — from extra relics and denser switchback labyrinths to multi-row `2dd`/`3dd` barricades, decoy-filled search catacombs, twin chasm bridges, and multi-curse global substitutions.
- **Timed Mode (`--timed` / `[t]` on title screen)**: Adds a live countdown timer to every chamber (pausing cleanly while `:help` is open). If time runs out before you reach the stairs, the chamber collapses and you must retry the floor or start over from Chapter I.

---

## ⚡ The Curse of the Arrow Keys

In the realm of **VIM-CRAWLER**, the arrow keys are ancient cursed relics!
Reaching for an arrow key triggers **The Arrow Curse**: a magical phantom shocks your fingers, repels your keystroke, and adds a penalty strike to your purity score.

True Vim masters stay anchored on the **Home Row** (`h`, `j`, `k`, `l`) and navigate at the speed of thought.

---

## 🗺️ The 9 Chambers of Modal Mastery

Each floor of the dungeon introduces a core tenet of Vim through interactive environmental puzzles:

### 🏰 Chapter I: The Curse of the Arrow Keys
* **Focus:** `h` (left), `j` (down), `k` (up), `l` (right)
* **Trial:** Navigate the corridors of the Crypt of Vi using only your right hand on the home row (`j`/`k`/`l`, reaching left for `h`). Collect the relic scroll(s) `*` without touching any arrow keys to unlock the stone stairs `>`.

### 🌌 Chapter II: The Void of Words
* **Focus:** `w` (next word), `b` (previous word), `e` (end of word)
* **Trial:** Leap across floating stone plinths (`[BEG]`, `[LEAP]`, `[SWIFT]`, `[OVER]`) above the bottomless chasm using word motions.

### ⚡ Chapter III: Boundaries & Multipliers
* **Focus:** `0` (start of line), `$` (end of line), `^` (first non-space), counts (`2j`, `5j`, `30h`)
* **Trial:** Cross long switchback corridors at full speed. Use `$` to zip directly onto eastern Star Gems `*`, `0` to snap back to the start, and numeric count multipliers to clear massive distances in a single keystroke.

### 🗡️ Chapter IV: The Blade of Deletion
* **Focus:** `x` (delete character), `dw` (delete word), `dd` (delete line), `u` (undo)
* **Trial:** Cleanse the corrupted archive! Squash scurrying spider bugs `s` with `x`, banish word-beasts (`[GLITCH]`, `[BUG]`, `[ERROR]`, ...) with `dw`, and cleave down bramble barricades (`BBBBBBBBBBBBBBB`) with `dd` (`2dd`/`3dd` on higher difficulties). If you make a mistake, rewind time with `u`.

### 📜 Chapter V: The Inscription Chamber
* **Focus:** `i` (insert mode), `a` (append), `cw` (change word), `<Esc>` (normal mode)
* **Trial:** The Door of Truth `[+]` is sealed by unfinished code incantations. Move onto the blanks, enter **INSERT** mode (`cw` or `i`), type the password, and press `<Esc>` to return to **NORMAL** mode — watching `[+]` flip to `[/]` and reveal the exit stairs `>`.

### 🔮 Chapter VI: Chamber of Transmutation
* **Focus:** `f{char}` (find forward), `F{char}` (find backward), `t{char}` (till char), `r{char}` (replace character), `cw` (change word)
* **Trial:** Snipe across rooms straight to Star relics `*` with `f*` / `F*`, then transmute corrupted lock runes (e.g. `[closed]` → `[opened]`) using `r` or `cw` + `<Esc>` to unlock the vault door `[+]` → `[/]` and materialize the stairs `>`.

### 🔍 Chapter VII: The Catacombs of Search
* **Focus:** `/pattern` (search forward), `?pattern` (search backward), `n` (next match), `N` (previous match)
* **Trial:** Cast `/KEY` (or `?KEY`) to lock onto golden `KEY` runes hidden behind dark catacomb walls and decoys, cycle through them with `n` and `N`, and warp to the exit with `/>`.

### 🏗️ Chapter VIII: The Mason's Arch
* **Focus:** `yw` (yank word), `yy` (yank line), `p` (put after cursor), `P` (put before cursor)
* **Trial:** Yank consecrated stone blueprints from the quarry pedestal with `yw` and put (`p`) them across the chasm gap(s) to forge the bridge to the stairs `>`.

### 👑 Chapter IX: The Sanctum of Master Bram
* **Focus:** `:%s/old/new/g` (global substitute), `:w` (save progress), `:wq` (save & quit)
* **Trial:** Tribute to Bram Moolenaar, creator of Vim. Cast global substitute rituals (`:%s/darkness/light/g`, plus additional curses on Medium/Hard), write your legend with `:w`, and step through the Exit Gate `>` to ascend as a **Vim Grandmaster**!

---

## 📖 The Sacred Vim Grimoire (In-Game Cheat Sheet)

At any time during the game, type `:help` or `:h` to open the full in-game codex overlay.

### Modes
* **NORMAL MODE:** Movement and commands (default). Press `<Esc>` to return here.
* **INSERT MODE:** Press `i`, `a`, `I`, `A`, `o`, `O`, or `cw` to type text, then `<Esc>`!
* **EX MODE (`:`):** Dungeon meta-commands (`:w`, `:q`, `:help`, `:%s/old/new/g`).
* **SEARCH MODE (`/` or `?`):** Forward or backward pattern search through the chamber.

### Motions & Navigation
| Key | Action |
|---|---|
| `h` / `j` / `k` / `l` | Left / Down / Up / Right |
| `w` / `b` / `e` | Next word / Back word / End of word |
| `0` / `$` / `^` | Start of line / End of line / First non-space |
| `gg` / `G` | Top / Bottom of floor |
| `[count]motion` | Multiplier (e.g. `5j`, `3w`, `30h`) |
| `f{c}` / `F{c}` | Find character forward / backward on line |
| `t{c}` / `T{c}` | Till character forward / backward on line |

### Operators & Editing
| Key | Action |
|---|---|
| `x` / `X` | Delete character under / before cursor |
| `dw` / `dd` | Delete word / Delete entire line (`2dd`, `3dd`) |
| `d$` / `d0` | Delete to end of line / Delete to start of line |
| `cw` / `cc` | Change word / Change line (enters Insert mode; `c$`/`c0` also supported) |
| `yw` / `yy` | Yank (copy) word / line into register |
| `p` / `P` | Put (paste) after / before cursor |
| `r{c}` / `~` | Replace single character / Toggle case |
| `u` | Undo last edit |

### Ex Commands
| Command | Action |
|---|---|
| `:w` / `:write` | Save dungeon progress to `savegame.json` |
| `:q` / `:q!` / `:quit` | Quit the dungeon safely |
| `:wq` / `:x` | Save and quit |
| `:help` / `:h` | Open/close the Sacred Grimoire overlay |
| `:<number>` | Jump to line number (e.g. `:5`) |
| `:%s/old/new/g` | Global search and replace (`:s/old/new/g` for current line) |

---

## 🧪 Testing & Verification

Run the automated integration test suite covering all 9 chapters, all 3 difficulty levels (27 maps), randomized ASCII title banners & controls, and Timed Mode:

```bash
python3 tests/test_game.py
```

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).
