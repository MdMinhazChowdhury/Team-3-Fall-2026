# Test Cases - Blackjack Simulator (Phase 3 final)

IEEE 829 format: ID, type, description with expected result, number of inputs run, actual result.
Pass = actual result matched expected result.

## Unit

| ID | Type | Description / Expected Result | Inputs | Result |
|---|---|---|---|---|
| AC-01 | Sunny | Hash has algorithm, iterations, salt, digest; no plain text; same password -> different hashes. | 1 | Pass |
| AC-02 | Rainy | Corrupt or foreign hash strings fail closed instead of raising. | 5 | Pass |
| AC-03 | Sunny | After register + login the password text appears nowhere in the users table. | 1 | Pass |
| AC-04 | Sunny | A new account is a Player with the 1,000-chip starting balance, unlocked. | 1 | Pass |
| AC-05 | Rainy | Usernames must be 3-20 letters/numbers/_ ; passwords 8-128 chars. | 8 | Pass |
| AC-06 | Boundary | Exactly 3/20-char usernames and 8/128-char passwords are allowed. | 2 | Pass |
| AC-07 | Rainy | 'Tyler' can't be registered once 'tyler' exists. | 1 | Pass |
| AC-08 | Sunny | Correct password returns the Player with balance, stats, and settings loaded. | 1 | Pass |
| AC-09 | Rainy | The error doesn't reveal whether the username exists. | 1 | Pass |
| AC-10 | Boundary | 4 failures leave the account open; the 5th locks it. | 1 | Pass |
| AC-11 | Rainy | Once locked, even the right password fails until an admin unlocks. | 1 | Pass |
| AC-12 | Boundary | 4 failures then a success -> count back to 0, so 4 more failures don't lock. | 1 | Pass |
| AC-13 | Rainy | Non-string input fails without raising. | 3 | Pass |
| AC-14 | Rainy | PlaceBet only takes positive whole numbers within the balance. | 7 | Pass |
| AC-15 | Boundary | All-in works; adjustBalance can't push the balance below 0. | 1 | Pass |
| AC-16 | Sunny | Blackjacks count as wins, busts as losses; win rate = wins / hands. | 1 | Pass |
| AC-17 | Boundary | No division by zero before the first hand. | 1 | Pass |
| AC-18 | Sunny | Unlock resets failed attempts and status; the log has the admin and a timestamp. | 1 | Pass |
| AC-19 | Sunny | Balance change is saved and logged as 'old -> new'. | 1 | Pass |
| AC-20 | Rainy | Negative or non-numeric balances are rejected and nothing is logged. | 9 | Pass |
| AC-21 | Boundary | A balance of exactly 0 is allowed. | 1 | Pass |
| AC-22 | Rainy | 'Player not found' for missing users; admins aren't returned as players. | 1 | Pass |
| AC-23 | Rainy | An Admin object that hasn't logged in can't change anything. | 1 | Pass |
| AC-24 | Sunny | Stored role -> class; a new role is added by registering a class. | 1 | Pass |
| UT-C01 | Sunny | Number cards = face value, J/Q/K = 10, Ace = 11 (soft value). | 7 | Pass |
| UT-C02 | Sunny | flip() toggles face up/down. | 1 | Pass |
| UT-C03 | Rainy | Invalid rank or suit raises ValueError. | 4 | Pass |
| UT-C04 | Boundary | Lowest (Ace=1) and highest (King=13) ranks are valid. | 2 | Pass |
| UT-D01 | Sunny | New deck has 52 cards, no duplicates, 13 of each suit. | 1 | Pass |
| UT-D02 | Sunny | draw() returns the top card face up and shrinks the deck. | 1 | Pass |
| UT-D03 | Sunny | Shuffling changes order but not contents. | 1 | Pass |
| UT-D04 | Sunny | Over many shuffles each card lands in position 0 about equally often. [NFR6] | 1 | Pass |
| UT-D05 | Boundary | The 52nd draw works; the 53rd raises IndexError. | 1 | Pass |
| UT-D06 | Sunny | reset() after drawing restores 52 cards. | 1 | Pass |
| UT-D07 | Sunny | StackedDeck draws in the given order and ignores shuffle(). | 1 | Pass |
| UT-F01 | Sunny | Factory returns the right class for each object. | 1 | Pass |
| UT-F02 | Sunny | 'AH 10D KS' parses to the right ranks and suits. | 1 | Pass |
| UT-F03 | Sunny | A new deck type can be added without changing Game (extensibility). | 1 | Pass |
| UT-F04 | Sunny | A variant dealer (hits soft 17) plugs in through the factory. | 1 | Pass |
| UT-F05 | Rainy | Unknown deck/dealer names raise ValueError. | 1 | Pass |
| UT-F06 | Rainy | Malformed card codes raise an error. | 1 | Pass |
| UT-F07 | Sunny | Factory builds a StackedDeck that keeps its order. | 1 | Pass |
| UT-G01 | Sunny | Chips returned for a 100 bet: win 1:1, blackjack 3:2, push = bet, loss/bust = 0. | 5 | Pass |
| UT-G02 | Boundary | Odd 3:2 payouts round down to whole chips (25 -> 25 + 37). | 3 | Pass |
| UT-G03 | Boundary | Every outcome case, including both-bust and blackjack vs 21. | 9 | Pass |
| UT-G04 | Sunny | A bet within the balance is accepted. | 1 | Pass |
| UT-G05 | Boundary | Betting the exact balance is allowed. | 1 | Pass |
| UT-G06 | Rainy | Over balance, zero, negative, non-integer, and non-numeric bets are rejected. | 7 | Pass |
| UT-G07 | Rainy | A player with 0 chips can't bet anything. | 1 | Pass |
| UT-G08 | Rainy | Actions are blocked when no round is in progress. | 1 | Pass |
| UT-G09 | Rainy | Unknown action names are rejected. | 1 | Pass |
| UT-G10 | Sunny | Explanation compares the player's total to the dealer's. [FR5] | 1 | Pass |
| UT-G11 | Sunny | Rules and card values are available to the GUI. [FR1] | 1 | Pass |
| UT-H01 | Sunny | Totals, including soft/hard aces (FR13). | 8 | Pass |
| UT-H02 | Sunny | isSoft() is True only while an ace counts as 11. | 1 | Pass |
| UT-H03 | Sunny | Ace + 10-value card on two cards is blackjack. | 3 | Pass |
| UT-H04 | Boundary | 21 with three cards is not blackjack. | 1 | Pass |
| UT-H05 | Boundary | A+K on a split hand is 21, not a natural. | 1 | Pass |
| UT-H06 | Boundary | 21 is not bust, 22 is. | 1 | Pass |
| UT-H07 | Sunny | visibleValue() ignores face-down cards. | 1 | Pass |
| UT-H08 | Sunny | Same-rank pairs can be split. | 3 | Pass |
| UT-H09 | Rainy | Non-pairs (including mixed 10-value cards) and 3-card hands can't split. | 4 | Pass |
| UT-H10 | Sunny | Double allowed on the first two cards. | 1 | Pass |
| UT-H11 | Rainy | No double after hitting, after doubling, or after standing. | 1 | Pass |
| UT-DL01 | Sunny | Dealer with 12 hits 3 then 2 and stands on 17 (FR8). | 1 | Pass |
| UT-DL02 | Boundary | Hits on 16, stands on hard 17 and soft 17. | 3 | Pass |
| UT-DL03 | Sunny | Dealer with 16 drawing a 10 busts at 26. | 1 | Pass |
| UT-DL04 | Sunny | revealHiddenCard() turns every card face up. | 1 | Pass |

## Integration

| ID | Type | Description / Expected Result | Inputs | Result |
|---|---|---|---|---|
| FS-01 | Sunny | Balance and stats carry over a logout/login after a real round. | 1 | Pass |
| FS-02 | Sunny | 300 random rounds with the real classes; after each, the stored balance, the in-memory balance, and 1000 + sum of stored payouts all agree. | 1 | Pass |
| FS-03 | Sunny | Player.stats updated by Game equals the stats recomputed from the database. | 1 | Pass |
| FS-04 | Boundary | Process killed mid-round with the real DatabaseManager. After restart the balance is the one from the end of the last finished round and every finished hand is saved. [NFR5] | 1 | Pass |
| FS-05 | Rainy | With a 0 balance the real Player can't start a round. [FR2] | 1 | Pass |
| IT-01 | Sunny | 19 vs dealer 18 -> win 1:1, saved to DB, stats updated. | 1 | Pass |
| IT-02 | Sunny | 12 hits a 6 -> 18, beats dealer 17. | 1 | Pass |
| IT-03 | Sunny | Player busts -> round ends at once, dealer draws nothing, bet lost. | 1 | Pass |
| IT-04 | Boundary | Reaching 21 by hitting finishes the hand automatically. | 1 | Pass |
| IT-05 | Sunny | Dealer 16 hits a King and busts; player 18 wins. | 1 | Pass |
| IT-06 | Sunny | Player 17 vs dealer 20 -> loss. | 1 | Pass |
| IT-07 | Sunny | 18 vs 18 -> push, balance unchanged. | 1 | Pass |
| IT-08 | Sunny | Player natural ends the round immediately and pays 3:2. | 1 | Pass |
| IT-09 | Sunny | Dealer natural -> player loses before acting. | 1 | Pass |
| IT-10 | Boundary | Both naturals -> push. | 1 | Pass |
| IT-11 | Sunny | 11 doubles, draws exactly one card (10 -> 21), bet doubled, paid 1:1 on 200. | 1 | Pass |
| IT-12 | Rainy | Doubling after hitting is rejected and nothing changes. | 1 | Pass |
| IT-13 | Rainy | Can't double when the remaining balance is less than the bet. | 1 | Pass |
| IT-14 | Boundary | Remaining balance == bet -> double allowed, balance goes to 0 during the hand. | 1 | Pass |
| IT-15 | Sunny | 8-8 split, each hand gets a card, played in order, both paid. | 1 | Pass |
| IT-16 | Rainy | 8-9 can't be split. | 1 | Pass |
| IT-17 | Rainy | Drawing another 8 after a split can't be split again. | 1 | Pass |
| IT-18 | Boundary | Split aces get one card each and stand; A+K after a split is 21 paid 1:1, not 3:2. | 1 | Pass |
| IT-19 | Rainy | Can't split when the balance can't cover the second bet. | 1 | Pass |
| IT-20 | Rainy | Rejected bet -> no cards dealt, balance unchanged, still betting. | 1 | Pass |
| IT-21 | Boundary | All-in loss -> balance 0 -> next bet rejected (FR2). | 1 | Pass |
| IT-22 | Rainy | Can't start a round while one is in progress. | 1 | Pass |
| IT-23 | Rainy | Actions after the round ends are rejected. | 1 | Pass |
| IT-24 | Sunny | GUI button state: all four on a fresh pair, only hit/stand after a hit. | 1 | Pass |
| IT-25 | Sunny | Dealer's second card is face down until the dealer plays. | 1 | Pass |
| IT-26 | Sunny | 2,000 rounds with a shuffled deck and random legal actions. Balance always equals start + sum of saved payouts, every hand is saved, the balance is saved once per round, and the deck reshuffles without errors. | 1 | Pass |

## Service (API)

| ID | Type | Description / Expected Result | Inputs | Result |
|---|---|---|---|---|
| SV-01 | Sunny | Betting -> player_turn (after startRound) -> round_over (after the last action) -> player_turn again on the next bet. | 1 | Pass |
| SV-02 | Sunny | Actions return bool, availableActions() returns a list of action names, resolveRound() returns a list of outcomes, getRules() returns text, lastError is a string. | 1 | Pass |
| SV-03 | Rainy | Each illegal call returns False, sets a readable lastError, and leaves balance, deck, hands, and state unchanged. | 7 | Pass |
| SV-04 | Sunny | A successful call clears the previous error message. | 1 | Pass |
| SV-05 | Boundary | Over 1,500 random rounds, every action listed by availableActions() succeeds and every action not listed is rejected (so GUI buttons never lie). | 1 | Pass |
| SV-06 | Sunny | Every RoundResult has a known outcome, an int payout matching the outcome, and a non-empty explanation. | 1 | Pass |

## Database

| ID | Type | Description / Expected Result | Inputs | Result |
|---|---|---|---|---|
| DB-01 | Sunny | The first round creates the player's balance row and a hand row. [Create] | 1 | Pass |
| DB-02 | Sunny | The stored hand has exactly the cards, actions, bet, outcome, and payout played. [Read] | 1 | Pass |
| DB-03 | Sunny | After several rounds there is still one balance row, holding the latest balance. [Update] | 1 | Pass |
| DB-04 | Sunny | Deleting one player's history leaves other players' data untouched. [Delete] | 1 | Pass |
| DB-05 | Boundary | A split stores two hand rows with their own bets; a doubled hand stores the doubled bet. | 1 | Pass |
| DB-06 | Rainy | A username containing SQL is stored as plain text (parameterized queries); no table is dropped. Shows the query style Person B's DatabaseManager should use. | 1 | Pass |
| DB-07 | Rainy | The balance column rejects negative values, so corrupt data can't be saved. | 1 | Pass |
| DM-01 | Sunny | User row created on register, read back by getUser, updated by saveUser. | 1 | Pass |
| DM-02 | Sunny | A finished hand stores bet, both hands' cards, actions, outcome, payout (FR10). | 1 | Pass |
| DM-03 | Sunny | Stored balance equals the in-memory balance once the round ends (NFR5). | 1 | Pass |
| DM-04 | Sunny | GetHandHistory returns the newest hand first; limit caps the rows. | 1 | Pass |
| DM-05 | Sunny | GetStats matches the hands saved (FR10). | 1 | Pass |
| DM-06 | Boundary | A new player has all-zero stats (no division by zero). | 1 | Pass |
| DM-07 | Rainy | If the hand insert fails, the balance update is rolled back too. | 1 | Pass |
| DM-08 | Sunny | Closing and reopening the file keeps users, balance, and history (O3). | 1 | Pass |
| DM-09 | Rainy | Parameterized queries - SQL in a lookup is treated as text, tables survive. | 1 | Pass |
| DM-10 | Rainy | The balance column can't hold a negative number. | 1 | Pass |
| DM-11 | Sunny | A split round saves one row per hand; the doubled hand stores the doubled bet. | 1 | Pass |
| DM-12 | Sunny | [Delete] removing an account cascades to its hands, other players untouched. | 1 | Pass |

## Performance (NFR3)

| ID | Type | Description / Expected Result | Inputs | Result |
|---|---|---|---|---|
| PT-01 | Sunny | 2,000 random rounds (stub DB). Every call, including the one that ends the round and runs the dealer, finishes under 1 s; 99th percentile under 10 ms. | 1 | Pass |
| PT-02 | Sunny | 500 rounds saving to a real SQLite file. Slowest call (including disk writes) is under 1 s. | 1 | Pass |
| PT-03 | Boundary | Worst-case dealer turn (dealer starts at soft 12 from two aces and draws small cards to 17). Standing to round result takes under 1 s. | 1 | Pass |
| PT-04 | Boundary | 20,000 rounds back to back: no errors, memory does not grow (under 1 MB growth between round 2,000 and round 20,000), and total time under 20 s. | 1 | Pass |

## Reliability (NFR5)

| ID | Type | Description / Expected Result | Inputs | Result |
|---|---|---|---|---|
| RL-01 | Sunny | After each of 200 rounds, the SQLite file holds every hand so far and the current balance. | 1 | Pass |
| RL-02 | Sunny | The program is killed (os._exit) with a bet placed and a round in progress after 25+ rounds. On restart the file has the balance from the end of the last finished round (the unfinished bet is not saved); only the round in progress is lost. | 1 | Pass |
| RL-03 | Boundary | Killed right after a round finishes: saved balance matches exactly, nothing lost. | 1 | Pass |
| RL-04 | Rainy | SaveHand raises -> round still finishes and pays out, the error is reported in saveErrors, and the hand is kept in pendingSaves. | 1 | Pass |
| RL-05 | Sunny | A hand that failed to save is saved at the end of the next round, in order. | 1 | Pass |
| RL-06 | Rainy | UpdateBalance raises -> error reported, round not affected; the next round saves the correct current balance. | 1 | Pass |
| RL-07 | Rainy | SaveHand returning False (not raising) is also treated as a failed save. | 1 | Pass |
| RL-08 | Boundary | Database down for 30 rounds, then back: every hand is saved exactly once, in order. | 1 | Pass |

## Security

| ID | Type | Description / Expected Result | Inputs | Result |
|---|---|---|---|---|
| SC-01 | Rainy | Oversized, negative, fractional, NaN, infinite, string, bytes, list, bool and float bets are rejected and change nothing. | 13 | Pass |
| SC-02 | Rainy | Calling doubleDown() directly with too few chips is rejected. Before the fix the bet doubled without being paid for, giving free chips. [defect D1] | 1 | Pass |
| SC-03 | Rainy | Calling split() directly on a non-pair, or without chips, is rejected. [defect D1] | 1 | Pass |
| SC-04 | Rainy | Hit/stand/double on a hand that isn't in play (a made-up hand, or the first split hand after it finished) are rejected. [defect D1] | 1 | Pass |
| SC-05 | Rainy | Calling resolveRound() again after the round ended doesn't pay again. Before the fix, every extra call paid the winnings again. [defect D2] | 1 | Pass |
| SC-06 | Rainy | resolveRound() while the player is still deciding is rejected. [defect D2] | 1 | Pass |
| SC-07 | Rainy | 20,000 random calls (valid and invalid bets, real and fake actions, direct method calls, stray resolveRound calls). After every call: balance >= 0, balance = start + sum of saved payouts once a round ends, and no card appears twice on the table. | 1 | Pass |
| SC-08 | Boundary | 3,000 all-in rounds that double or split whenever allowed: balance never goes below 0 and a broke player can't bet. | 1 | Pass |
| SC-09 | Sunny | The default deck uses the OS random source (random.SystemRandom). Seeding Python's random module does not make the deck order repeat, and 200 new decks are all in different orders. | 1 | Pass |
| SC-10 | Boundary | When the deck runs out mid-round, the new deck leaves out the cards already on the table. Before the fix, 288 of 2,000 forced cases dealt a card that was already on the table. [defect D3] | 1 | Pass |
| SC-11 | Boundary | Very large balances and bets are paid exactly (Python ints don't overflow). | 1 | Pass |

## Fairness / Portability / Maintainability (NFR6, 7, 10)

| ID | Type | Description / Expected Result | Inputs | Result |
|---|---|---|---|---|
| FA-01 | Sunny | The dealer's turn works with a deck that only allows draw(); it never reads, counts, or reorders undealt cards, and takes cards strictly in order from the top. [NFR6] | 1 | Pass |
| FA-02 | Sunny | Chi-square test over 52,000 shuffles: the Ace of Spades is equally likely to land in each of the 52 positions (statistic below the 0.1% critical value of 87.97 for 51 df). [NFR6] | 1 | Pass |
| MT-01 | Sunny | No module in src/blackjack imports a GUI library. [NFR10] | 1 | Pass |
| MT-02 | Sunny | Src/blackjack imports only the Python standard library and nothing tied to Windows, macOS, or Linux. [NFR7] | 1 | Pass |

## GUI

| ID | Type | Description / Expected Result | Inputs | Result |
|---|---|---|---|---|
| GU-01 | Rainy | Register form shows the error and creates nothing. | 4 | Pass |
| GU-02 | Rainy | Empty fields are caught before the database; a wrong password shows the generic error and the password box is cleared. | 1 | Pass |
| GU-03 | Sunny | Every password entry hides what is typed. [NFR4] | 1 | Pass |
| GU-04 | Sunny | New account -> main menu showing the balance from the database. | 1 | Pass |
| GU-05 | Rainy | Opening a logged-in screen without a session goes back to the start screen. | 1 | Pass |
| GU-06 | Rainy | A player who tries to open the admin panel is denied and the attempt is logged. | 1 | Pass |
| GU-07 | Sunny | Rules screen opens from the start screen and shows card values. [NFR2, FR1] | 1 | Pass |
| GU-08 | Sunny | 25 + 50 + 100 shows Bet: 175; Clear resets to 0. | 1 | Pass |
| GU-09 | Rainy | Chips can't push the bet past the balance; 'Insufficient chips' is shown. [FR2] | 1 | Pass |
| GU-10 | Rainy | Pressing Bet with an empty bet shows a message and starts nothing. | 1 | Pass |
| GU-11 | Sunny | Integration - bet 100, hit, win. Screen shows the result, balance 1,100, and the database has the hand and the new balance. | 1 | Pass |
| GU-12 | Sunny | Action buttons are enabled exactly when Game allows the action. [FR7] | 1 | Pass |
| GU-13 | Rainy | Chips/Bet are disabled mid-round and leaving the table is blocked. | 1 | Pass |
| GU-14 | Sunny | A whole round with only the keyboard: 3 (100), Enter, H. [NFR8] | 1 | Pass |
| GU-15 | Boundary | From the last action to the result on screen (dealer turn, payout, save, redraw) takes under 1 second. [NFR3] | 1 | Pass |
| GU-16 | Boundary | With 0 chips, Play shows the 'out of chips' message instead of the table. | 1 | Pass |
| GU-17 | Boundary | A new player sees 'No games played yet.' and a dash for win rate. | 1 | Pass |
| GU-18 | Sunny | After a round the stats and history screens show the database values. | 1 | Pass |
| GU-19 | Sunny | Table color and card back persist across logout/login and recolor screens. [NFR1] | 1 | Pass |
| GU-20 | Sunny | Locked player -> admin searches, unlocks, sets balance; player can log in again. | 1 | Pass |
| GU-21 | Rainy | Unknown player and invalid balance show errors and change nothing. | 1 | Pass |
