# Team-3-Fall-2026
## Blackjack Simulator - Game Logic (Sprint 1, Person C)

Game logic only, no GUI code (NFR10). Player, Stats, and DatabaseManager are stubbed in `tests/stubs.py` until the real classes are ready.

### Layout
```
src/blackjack/
  card.py      Card
  deck.py      Deck (Fisher-Yates, NFR6), StackedDeck (fixed order, for tests)
  hand.py      Hand (soft/hard aces, blackjack, bust, canSplit, canDouble)
  dealer.py    Dealer (hits until 17+, FR8)
  game.py      Game (betting, actions, scoring, payouts, saving, rules text)
  factory.py   GameFactory (creates every game object; register new deck/dealer types)
tests/
  stubs.py     PlayerStub, StatsStub, DatabaseManagerStub
  unit/        Card, Deck, Hand, Dealer, Game methods, Factory
  integration/ Full rounds: Game + Deck + Hand + Dealer + Factory + stubs
docs/test_cases.md   Test case list with results
```

### Run tests
```
pip install pytest
python -m pytest            # all
python -m pytest -m rainy   # only rainy-day (also: sunny, boundary)
```

### Using it from the GUI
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
Game.getRules()                     # rules + card values text (FR1)
```

### Interface expected from Player / DatabaseManager
| Call | Notes |
|---|---|
| `player.getBalance() -> int` | |
| `player.placeBet(amount) -> bool` | deducts `amount`; called again for double/split |
| `player.adjustBalance(amount)` | adds chips returned at the end of a round |
| `player.stats.update(outcome, payout)` | `payout` = net chip change for the hand |
| `db.saveHand(player, hand, outcome, payout) -> bool` | once per hand; `hand.actions` holds the actions taken |
| `db.updateBalance(player)` | once per round, after payouts (NFR5) |

### Rule decisions
- Dealer stands on all 17s, including soft 17.
- One split per round. Split aces get one card each. 21 after a split is not blackjack (pays 1:1).
- Double allowed on any two-card hand, including after a split.
- Blackjack 3:2 rounds down to whole chips (bet 25 pays 37).
- Dealer checks for blackjack right after the deal; either natural ends the round.
- New shuffled deck when fewer than 15 cards remain, or if the deck empties mid-round.
