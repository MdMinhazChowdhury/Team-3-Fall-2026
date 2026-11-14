# Blackjack Simulator - Game Logic (Person C)

Game logic only, no GUI code (NFR10). Player, Stats, and DatabaseManager are stubbed in `tests/stubs.py` until the real classes are ready.

## Layout
```
src/blackjack/
  card.py      Card
  deck.py      Deck (Fisher-Yates, NFR6), StackedDeck (fixed order, for tests)
  hand.py      Hand (soft/hard aces, blackjack, bust, canSplit, canDouble)
  dealer.py    Dealer (hits until 17+, FR8)
  game.py      Game (betting, actions, scoring, payouts, saving, rules text)
  factory.py   GameFactory (creates every game object; register new deck/dealer types)
tests/
  stubs.py       PlayerStub, StatsStub, DatabaseManagerStub
  sqlite_db.py   SQLite test double for DatabaseManager (real file writes)
  helpers.py     Shared helpers for Sprint 2 tests
  unit/          Card, Deck, Hand, Dealer, Game methods, Factory           (Sprint 1)
  integration/   Full rounds with all logic classes + stubs                (Sprint 1)
  service/       Game's public interface: return types, state, errors      (Sprint 2)
  database/      Create/read/update/delete of saved hands and balances     (Sprint 2)
  nfr/           Performance (NFR3), reliability (NFR5), security,
                 fairness/portability/maintainability (NFR6, 7, 10)        (Sprint 2)
benchmarks/nfr3_performance.py   Timing table for NFR3
tools/test_inventory.py          Builds docs/test_cases.md from test results
docs/
  test_cases.md                     Every test case with its result
  defects.md                        Defect status summary (D1-D3)
  nfr3_benchmark.md                 Benchmark results
  test_log_full.txt                 Full pytest -v log
  regression_log_sprint1_tests.txt  Sprint 1 tests re-run after the fixes
```

## Run tests
```
pip install pytest
python -m pytest            # all
python -m pytest -m rainy   # only rainy-day (also: sunny, boundary)
python -m pytest -m security   # also: performance, reliability, regression
python benchmarks/nfr3_performance.py
```

## Using it from the GUI
```python
from blackjack import GameFactory

game = GameFactory().create_game(player, db)
if not game.startRound(bet):        # False -> show game.lastError
    ...
game.availableActions()             # e.g. ["hit", "stand", "double", "split"] -> enable buttons
game.playerAction("hit")            # False -> show game.lastError
game.dealer.hand.visibleValue()     # dealer total without the hole card
if game.state == "round_over":
    for r in game.results:          # one per hand (two after a split)
        r.outcome, r.payout, r.explanation
    if game.saveErrors:             # database problem: show a warning, the game keeps going
        ...
Game.getRules()                     # rules + card values text (FR1)
```

## Interface expected from Player / DatabaseManager
| Call | Notes |
|---|---|
| `player.getBalance() -> int` | |
| `player.placeBet(amount) -> bool` | deducts `amount`; called again for double/split |
| `player.adjustBalance(amount)` | adds chips returned at the end of a round |
| `player.stats.update(outcome, payout)` | `payout` = net chip change for the hand |
| `db.saveHand(player, hand, outcome, payout) -> bool` | once per hand; `hand.actions` holds the actions taken |
| `db.updateBalance(player)` | once per round, after payouts (NFR5) |

## Saving (NFR5)
Game calls `saveHand` once per hand and `updateBalance` once per round, right after the round ends. If either raises or `saveHand` returns False, the round still finishes, the error is listed in `game.saveErrors`, and unsaved hands are kept in `game.pendingSaves` and saved again at the end of the next round. A crash can lose at most the round in progress.

## Rule decisions
- Dealer stands on all 17s, including soft 17.
- One split per round. Split aces get one card each. 21 after a split is not blackjack (pays 1:1).
- Double allowed on any two-card hand, including after a split.
- Blackjack 3:2 rounds down to whole chips (bet 25 pays 37).
- Dealer checks for blackjack right after the deal; either natural ends the round.
- New shuffled deck when fewer than 15 cards remain, or if the deck empties mid-round.
