# Defect Status Summary - Game Logic (Person C)

Found during Sprint 2 security testing of the Sprint 1 code. Each fix has a regression test that fails on the Sprint 1 code and passes on the Sprint 2 code.

| ID | Component | Severity | Description | Fix | Regression tests | Status |
|---|---|---|---|---|---|---|
| D1 | Game.hit / stand / doubleDown / split | High | The action methods only checked the rules when called through `playerAction()`. Calling `doubleDown()` directly with too few chips doubled the bet without taking the chips (free chips). Direct calls could also split a non-pair or act on a hand that wasn't in play. | Each action method now calls `validateAction()` itself and checks that `placeBet()` succeeded. | SC-02, SC-03, SC-04 | Fixed |
| D2 | Game.resolveRound | High | `resolveRound()` could be called again after a round ended, paying the winnings again each time. It could also be called mid-turn, ending the round early. | Runs only once per round, and only after every hand is finished; otherwise it changes nothing and sets `lastError`. | SC-05, SC-06 | Fixed |
| D3 | Game._reshuffle | Medium | When the deck ran out mid-round, the new 52-card deck included cards already on the table, so the same card could be dealt twice (288 of 2,000 forced cases). | Mid-round reshuffles remove the cards on the table (new `Deck.removeCards()`) before shuffling. | SC-10 | Fixed |

Regression: all 116 Sprint 1 test runs (70 test cases) pass unchanged after the fixes (Sprint 2). Phase 3 re-run of every Sprint 1 and Sprint 2 test after the new code: `docs/regression_log.txt` (174 runs, all pass).
