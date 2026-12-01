# Blackjack Simulator

CMSC 430 Software Engineering, Fall 2026 · Group 3 · Phase 3 final release (`v1.0`, branch `Phase-3-Final`)

## Purpose

A desktop blackjack game for casual players and students who want to learn and practice without risking money. Most free blackjack games are full of ads, push real gambling, or don't show how the rules are applied. This one uses virtual chips only, explains every result, enforces the rules, and saves every hand so players can look back at their decisions and track stats like win rate.


## Technology Stack

| Part | Technology |
|---|---|
| Language | Python 3.10+ (tested on 3.12 and 3.13) |
| GUI | Tkinter (ships with Python) |
| Storage | SQLite via the built-in `sqlite3` module |
| Password hashing | PBKDF2-HMAC-SHA256, 200,000 iterations, 16-byte random salt (`hashlib`) |
| Tests | pytest |

The game has no third-party runtime dependencies. pytest is only needed to run the tests.

**Design change:** the Phase 1 design named Pygame. We switched to Tkinter because NFR7 requires the game to run on "a standard Python installation". Tkinter ships with Python, and Pygame needs a separate install. Tkinter also provides text fields, masked password entry, and keyboard focus, which the login screens and NFR8 need.

## Setup and Run

```bash
git clone https://github.com/MdMinhazChowdhury/Team-3-Fall-2026.git
cd Team-3-Fall-2026
git checkout v1.0
python play.py
```

- Windows: use `py play.py` if `python` isn't on your PATH.
- Linux: if you get `No module named 'tkinter'`, install it with `sudo apt install python3-tk` (Debian/Ubuntu) or `sudo dnf install python3-tkinter` (Fedora).
- Data is saved to `~/.blackjack_simulator/blackjack.db`. Use `python play.py --db demo.db` to pick another file. A new file is created on first run.

**Admin account.** Admins are created from the command line, never from the GUI:

```bash
python play.py --create-admin admin        # prompts for a password
```

**Terminal version** (game logic only, no database): `python tools/play_cli.py`

## Tests

```bash
pip install pytest
python -m pytest                       # everything (GUI tests skip if there's no display)
python -m pytest -m gui                # one category: sunny, rainy, boundary, security,
                                       # performance, reliability, regression, gui
xvfb-run -a python -m pytest           # Linux without a screen: runs the GUI tests too
python benchmarks/nfr3_performance.py  # NFR3 timing table
```

**Result:** 172 test cases (267 runs) pass, 0 fail. Logs and the full list of test cases are in `docs/`:

| File | Contents |
|---|---|
| `docs/test_cases.md` | Every test case in IEEE 829 form (ID, type, expected result, inputs, result) |
| `docs/test_log_full.txt` | `pytest -v` output for the full suite |
| `docs/regression_log.txt` | All Sprint 1 and Sprint 2 tests re-run unchanged after the Phase 3 code |
| `docs/defects.md` | Defect status summary (D1-D3, all fixed) |
| `docs/nfr3_benchmark.md` | Performance results (slowest round 37 ms against a 1 s limit) |

| Suite | Cases | What it covers |
|---|---|---|
| Unit | 68 | Card, Deck, Hand, Dealer, Game, factories, User/Player/Admin/Stats, hashing, lockout |
| Integration | 31 | Full rounds with stubs (Sprint 1), and with the real Player + DatabaseManager + Game, including a killed process |
| Service (API) | 6 | Game's public interface used by the GUI |
| Database | 19 | Users, hands, stats, settings, admin log; CRUD, single-transaction saves, SQL injection |
| Performance / Reliability / Security / Fairness | 27 | NFR3, NFR5, NFR6, NFR7, NFR10, tampering, fuzzing |
| GUI | 21 | Form validation, display of backend data, button states, keyboard play, settings, admin panel, GUI to database |

## Main Features

| Feature | Requirements |
|---|---|
| Register and log in. Passwords are salted hashes and masked on screen. 5 wrong passwords lock the account. | FR3, NFR4 |
| Bet with 25/50/100 chips. Bets over the balance are blocked ("Insufficient chips"). | FR2 |
| Hit, stand, double down, split. Buttons for illegal actions are disabled, and Game rejects them anyway. | FR6, FR7 |
| Dealer reveals the hole card and hits until 17. Blackjack pays 3:2, a win 1:1, a push returns the bet. | FR8, FR9 |
| Plain-language explanation of each result, e.g. "Dealer busted with 24. Your 21 wins 100." | FR5 |
| Every hand (bet, both hands' cards, actions, outcome, payout) and the balance are saved after each round in one transaction | FR4, FR10, NFR5 |
| Stats screen (win rate, net chips, blackjacks, busts, biggest win/loss, doubles, splits) and a Recent Games history | FR10 |
| Card back and table color settings, saved to the account and applied at the next login | NFR1 |
| Rules and card values available from the start screen, main menu, and table | FR1, NFR2 |
| Every action works from the keyboard: 1/2/3 chips, Enter to bet, H/S/D/P, Esc. Text contrast is at least 4.5:1. | NFR8 |
| Admin panel: search a player, unlock an account, set a balance. Every change is logged with the admin and a timestamp, and non-admin access attempts are logged. | Admin use cases |
| Fisher-Yates shuffle using the OS random source | NFR6 |
| No ads, no purchases, no real money | NFR9 |

## Architecture

```
src/
  blackjack/            game logic + accounts + storage. No GUI imports (NFR10, test MT-01)
    card.py deck.py hand.py dealer.py   Card, Deck (Fisher-Yates), Hand, Dealer
    game.py             Game: betting, actions, rule checks, scoring, payouts, saving
    factory.py          GameFactory
    accounts.py         User, Player, Admin, Stats, UserFactory, password hashing
    database.py         DatabaseManager (SQLite)
  blackjack_gui/        Tkinter GUI, only calls the classes above
    app.py              main window, navigation, session
    screens.py          Start, Login, Register, Menu, Table, Stats, History, Settings, Rules, Admin
    cards.py theme.py   card drawing, colors
tests/                  unit/ integration/ service/ database/ nfr/ gui/  (+ stubs.py, sqlite_db.py test doubles)
docs/                   test cases, logs, defects, benchmark, screenshots/
tools/                  play_cli.py, screenshots.py, test_inventory.py
benchmarks/             nfr3_performance.py
play.py                 starts the game
```

```mermaid
flowchart LR
  GUI["blackjack_gui (Tkinter screens)"] -->|startRound / playerAction / availableActions| Game
  GUI -->|register / login| User
  GUI -->|stats, history, settings, admin log| DB[DatabaseManager]
  Game --> Player
  Game --> Dealer --> Hand --> Card
  Game --> Deck
  Game -->|saveHand / updateBalance| DB --> SQLite[(SQLite file)]
  User --> DB
  Admin -->|searchPlayer / unlockAccount / resetBalance| DB
```

## Factory Pattern

Objects are never built with direct constructor calls in the game or GUI code. Two factories handle it.

**`GameFactory`** (`src/blackjack/factory.py`) creates every Card, Deck, Hand, Dealer, and Game. Variants are registered by name, so new rules plug in without editing `Game` or the GUI:

```python
factory = GameFactory()
factory.register_deck("six_deck", SixDeckShoe)          # new deck type
factory.register_dealer("h17", DealerHitsSoft17)        # new house rule
game = factory.create_game(player, db, deck_type="six_deck", dealer_type="h17")
```

`Game` also uses the factory for the hands it creates mid-round (splits), so a custom `Hand` class set with `set_hand_class()` is used everywhere. The tests use the same mechanism to get a `StackedDeck` with a fixed card order. Tests UT-F01 to UT-F07 cover this, and UT-F03/UT-F04 add a new deck and a new dealer without changing `Game`.

**`UserFactory`** (`src/blackjack/accounts.py`) turns the role stored in the database into the right class (`player` → `Player`, `admin` → `Admin`). `DatabaseManager.getUser()` and `User.register()` both go through it, so adding a role is one line: `UserFactory.register("guest", GuestPlayer)`. Test AC-24 covers this.

## Screenshots

All screenshots are in `docs/screenshots/` and are regenerated by `tools/screenshots.py`.

| | |
|---|---|
| ![Start](docs/screenshots/01_start.png) Start screen | ![Menu](docs/screenshots/03_main_menu.png) Main menu |
| ![Turn](docs/screenshots/05_player_turn.png) Player's turn (hole card hidden) | ![Result](docs/screenshots/06_round_result.png) Result with explanation |
| ![Split](docs/screenshots/07_split.png) Split: active hand highlighted | ![Split result](docs/screenshots/08_split_result.png) Both split hands paid |
| ![Stats](docs/screenshots/11_stats.png) Statistics | ![History](docs/screenshots/12_history.png) Recent games |
| ![Settings](docs/screenshots/13_settings.png) Settings | ![Custom](docs/screenshots/15_custom_table.png) Saved table color and card back |
| ![Locked](docs/screenshots/16_account_locked.png) Locked after 5 failed logins | ![Admin](docs/screenshots/18_admin_after_changes.png) Admin: unlock + balance, logged |

## Known Limitations

- **One local player per running copy.** No online or multiplayer play (constraints C2, C4).
- **The balance is saved after each finished round** (NFR5). If the window is closed in the middle of a hand, that hand is discarded and the next login loads the balance from before it (the bet comes back). The Menu button is disabled mid-hand, so a player can't use this to back out of a bad hand from inside the game.
- **No password reset.** An admin can unlock an account, but a forgotten password can't be changed from the GUI.
- **Table rules are fixed:** one split per round, no insurance or surrender, single 52-card deck reshuffled below 15 cards, dealer stands on soft 17.
- **Admins are created from the command line** (`--create-admin`) and use the admin panel only. They don't play.
- **macOS draws native buttons,** so the colored chip buttons show the system style there.
- **GUI tests need a display.** They're skipped automatically without one; use `xvfb-run` on headless Linux.

## Contribution Summary

| Phase | Work | By |
|---|---|---|
| 1.1 Proposal, FRs/NFRs | Requirements and objectives | Team |
| 1.2 SRS / design | Functional requirements, assumptions | Kalena Ayala |
| | Overall description, constraints, NFR specs | Lily Soares |
| | Use cases, sequence diagrams, GUI mockup | Tyler Frailey |
| 2.1 Sprint 1 | Game logic (Card, Deck, Hand, Dealer, Game, GameFactory), unit and integration tests | Tyler Frailey |
| 2.2 Sprint 2 | NFR implementation (performance, reliability, security), defects D1-D3, service/database/NFR tests | Tyler Frailey |
| 3 Final | Accounts and DatabaseManager (Person B scope), Tkinter GUI (Person D scope), full-stack and GUI tests, README, release | Tyler Frailey |