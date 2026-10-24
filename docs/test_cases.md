# Test Cases - Game Logic (Person C)

Format follows IEEE 829: ID, description (input + expected result), type, actual result.
Actual result = Pass means the actual output matched the expected output.
Parametrized tests run once per input row; all rows must pass.

## Unit Tests

| ID | Test | Type | Description / Expected Result | Result |
|---|---|---|---|---|
| UT-C01 | `test_card_values` | sunny | number cards = face value, J/Q/K = 10, Ace = 11 (soft value). | Pass |
| UT-C02 | `test_card_flip` | sunny | flip() toggles face up/down. | Pass |
| UT-C03 | `test_card_rejects_invalid` | rainy | invalid rank or suit raises ValueError. | Pass |
| UT-C04 | `test_card_rank_bounds_accepted` | boundary | lowest (Ace=1) and highest (King=13) ranks are valid. | Pass |
| UT-D01 | `test_deck_has_52_unique_cards` | sunny | new deck has 52 cards, no duplicates, 13 of each suit. | Pass |
| UT-D02 | `test_draw_removes_top_card` | sunny | draw() returns the top card face up and shrinks the deck. | Pass |
| UT-D03 | `test_shuffle_keeps_same_cards` | sunny | shuffling changes order but not contents. | Pass |
|  | `test_shuffle_is_unbiased` | sunny | UT-D04 (NFR6): over many shuffles each card lands in position 0 about equally often. | Pass |
| UT-D05 | `test_draw_last_card_then_empty_raises` | boundary | the 52nd draw works; the 53rd raises IndexError. | Pass |
| UT-D06 | `test_reset_restores_full_deck` | sunny | reset() after drawing restores 52 cards. | Pass |
| UT-D07 | `test_stacked_deck_draw_order` | sunny | StackedDeck draws in the given order and ignores shuffle(). | Pass |
| UT-F01 | `test_creates_each_object` | sunny | factory returns the right class for each object. | Pass |
| UT-F02 | `test_create_cards_from_codes` | sunny | 'AH 10D KS' parses to the right ranks and suits. | Pass |
| UT-F03 | `test_register_new_deck_type` | sunny | a new deck type can be added without changing Game (extensibility). | Pass |
| UT-F04 | `test_register_new_dealer_type` | sunny | a variant dealer (hits soft 17) plugs in through the factory. | Pass |
| UT-F05 | `test_unknown_types_rejected` | rainy | unknown deck/dealer names raise ValueError. | Pass |
| UT-F06 | `test_bad_card_code_rejected` | rainy | malformed card codes raise an error. | Pass |
| UT-F07 | `test_stacked_deck_via_factory` | sunny | factory builds a StackedDeck that keeps its order. | Pass |
| UT-G01 | `test_calculate_payout` | sunny | chips returned for a 100 bet: win 1:1, blackjack 3:2, push = bet, loss/bust = 0. | Pass |
| UT-G02 | `test_blackjack_payout_rounds_down` | boundary | odd 3:2 payouts round down to whole chips (25 -> 25 + 37). | Pass |
| UT-G03 | `test_determine_outcome` | boundary | every outcome case, including both-bust and blackjack vs 21. | Pass |
| UT-G04 | `test_valid_bet` | sunny | a bet within the balance is accepted. | Pass |
| UT-G05 | `test_bet_equal_to_balance_allowed` | boundary | betting the exact balance is allowed. | Pass |
| UT-G06 | `test_invalid_bets_rejected` | rainy | over balance, zero, negative, non-integer, and non-numeric bets are rejected. | Pass |
| UT-G07 | `test_zero_balance_cannot_bet` | rainy | a player with 0 chips can't bet anything. | Pass |
| UT-G08 | `test_action_before_round_rejected` | rainy | actions are blocked when no round is in progress. | Pass |
| UT-G09 | `test_unknown_action_rejected` | rainy | unknown action names are rejected. | Pass |
|  | `test_explanations_mention_totals` | sunny | UT-G10 (FR5): explanation compares the player's total to the dealer's. | Pass |
|  | `test_rules_text_available` | sunny | UT-G11 (FR1): rules and card values are available to the GUI. | Pass |
| UT-H01 | `test_hand_value` | sunny | totals, including soft/hard aces (FR13). | Pass |
| UT-H02 | `test_soft_and_hard` | sunny | isSoft() is True only while an ace counts as 11. | Pass |
| UT-H03 | `test_blackjack` | sunny | Ace + 10-value card on two cards is blackjack. | Pass |
| UT-H04 | `test_three_card_21_is_not_blackjack` | boundary | 21 with three cards is not blackjack. | Pass |
| UT-H05 | `test_split_hand_21_is_not_blackjack` | boundary | A+K on a split hand is 21, not a natural. | Pass |
| UT-H06 | `test_bust_boundary` | boundary | 21 is not bust, 22 is. | Pass |
| UT-H07 | `test_hidden_card_excluded_from_visible_value` | sunny | visibleValue() ignores face-down cards. | Pass |
| UT-H08 | `test_can_split_pairs` | sunny | same-rank pairs can be split. | Pass |
| UT-H09 | `test_cannot_split_non_pairs` | rainy | non-pairs (including mixed 10-value cards) and 3-card hands can't split. | Pass |
| UT-H10 | `test_can_double_on_two_cards` | sunny | double allowed on the first two cards. | Pass |
| UT-H11 | `test_cannot_double_after_hit_or_twice` | rainy | no double after hitting, after doubling, or after standing. | Pass |
| UT-DL01 | `test_dealer_hits_until_17` | sunny | dealer with 12 hits 3 then 2 and stands on 17 (FR8). | Pass |
| UT-DL02 | `test_dealer_16_hits_17_stands` | boundary | hits on 16, stands on hard 17 and soft 17. | Pass |
| UT-DL03 | `test_dealer_can_bust` | sunny | dealer with 16 drawing a 10 busts at 26. | Pass |
| UT-DL04 | `test_dealer_reveals_hole_card` | sunny | revealHiddenCard() turns every card face up. | Pass |

## Integration Tests

| ID | Test | Type | Description / Expected Result | Result |
|---|---|---|---|---|
| IT-01 | `test_stand_and_win` | sunny | 19 vs dealer 18 -> win 1:1, saved to DB, stats updated. | Pass |
| IT-02 | `test_hit_then_win` | sunny | 12 hits a 6 -> 18, beats dealer 17. | Pass |
| IT-03 | `test_hit_and_bust_ends_round` | sunny | player busts -> round ends at once, dealer draws nothing, bet lost. | Pass |
| IT-04 | `test_hit_to_exactly_21_auto_stands` | boundary | reaching 21 by hitting finishes the hand automatically. | Pass |
| IT-05 | `test_dealer_hits_and_busts` | sunny | dealer 16 hits a King and busts; player 18 wins. | Pass |
| IT-06 | `test_dealer_wins_on_higher_total` | sunny | player 17 vs dealer 20 -> loss. | Pass |
| IT-07 | `test_push_returns_bet` | sunny | 18 vs 18 -> push, balance unchanged. | Pass |
| IT-08 | `test_player_blackjack_pays_3_to_2` | sunny | player natural ends the round immediately and pays 3:2. | Pass |
| IT-09 | `test_dealer_blackjack_ends_round` | sunny | dealer natural -> player loses before acting. | Pass |
| IT-10 | `test_both_blackjack_push` | boundary | both naturals -> push. | Pass |
| IT-11 | `test_double_down_win` | sunny | 11 doubles, draws exactly one card (10 -> 21), bet doubled, paid 1:1 on 200. | Pass |
| IT-12 | `test_double_after_hit_blocked` | rainy | doubling after hitting is rejected and nothing changes. | Pass |
| IT-13 | `test_double_without_enough_chips_blocked` | rainy | can't double when the remaining balance is less than the bet. | Pass |
| IT-14 | `test_double_with_exactly_enough_chips` | boundary | remaining balance == bet -> double allowed, balance goes to 0 during the hand. | Pass |
| IT-15 | `test_split_pair_plays_two_hands` | sunny | 8-8 split, each hand gets a card, played in order, both paid. | Pass |
| IT-16 | `test_split_non_pair_blocked` | rainy | 8-9 can't be split. | Pass |
| IT-17 | `test_only_one_split_per_round` | rainy | drawing another 8 after a split can't be split again. | Pass |
| IT-18 | `test_split_aces_one_card_each_no_blackjack` | boundary | split aces get one card each and stand; A+K after a split is 21 paid 1:1, not 3:2. | Pass |
| IT-19 | `test_split_without_enough_chips_blocked` | rainy | can't split when the balance can't cover the second bet. | Pass |
| IT-20 | `test_bet_over_balance_does_not_deal` | rainy | rejected bet -> no cards dealt, balance unchanged, still betting. | Pass |
| IT-21 | `test_bet_whole_balance_and_lose_then_cannot_bet` | boundary | all-in loss -> balance 0 -> next bet rejected (FR2). | Pass |
| IT-22 | `test_new_bet_during_round_blocked` | rainy | can't start a round while one is in progress. | Pass |
| IT-23 | `test_action_after_round_over_blocked` | rainy | actions after the round ends are rejected. | Pass |
| IT-24 | `test_available_actions` | sunny | GUI button state: all four on a fresh pair, only hit/stand after a hit. | Pass |
| IT-25 | `test_dealer_hole_card_hidden_during_player_turn` | sunny | dealer's second card is face down until the dealer plays. | Pass |
| IT-26 | `test_random_play_keeps_chip_accounting_consistent` | sunny | 2,000 rounds with a shuffled deck and random legal actions. Balance always equals start + sum of saved payouts, every hand is saved, the balance is saved once per round, and the deck reshuffles without errors. | Pass |
