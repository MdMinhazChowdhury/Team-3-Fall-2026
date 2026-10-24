"""Integration tests: Game + Deck + Hand + Dealer + Factory working together through full
rounds, with Player and DatabaseManager stubs.

Stacked deck order: player, dealer up, player, dealer hole, then each later draw.
"""
import random

import pytest

from blackjack.game import BETTING, BLACKJACK, BUST, LOSS, PLAYER_TURN, PUSH, ROUND_OVER, WIN
from stubs import DatabaseManagerStub, PlayerStub


# ---------- basic rounds ----------
@pytest.mark.sunny
def test_stand_and_win(make_game):
    """IT-01: 19 vs dealer 18 -> win 1:1, saved to DB, stats updated."""
    game, player, db = make_game("10H 10C 9D 8S")
    assert game.startRound(100)
    assert player.getBalance() == 900                  # bet deducted on placement
    assert game.playerAction("stand")
    assert game.state == ROUND_OVER
    assert [r.outcome for r in game.results] == [WIN]
    assert player.getBalance() == 1100
    assert db.saved_hands[0]["outcome"] == WIN and db.saved_hands[0]["payout"] == 100
    assert db.saved_hands[0]["actions"] == ["stand"]
    assert db.balance_saves == [1100]
    assert player.stats.updates == [(WIN, 100)]


@pytest.mark.sunny
def test_hit_then_win(make_game):
    """IT-02: 12 hits a 6 -> 18, beats dealer 17."""
    game, player, _ = make_game("10H 10C 2D 7S 6C")
    game.startRound(100)
    game.playerAction("hit")
    game.playerAction("stand")
    assert game.results[0].outcome == WIN
    assert game.results[0].hand.calculateValue() == 18


@pytest.mark.sunny
def test_hit_and_bust_ends_round(make_game):
    """IT-03: player busts -> round ends at once, dealer draws nothing, bet lost."""
    game, player, db = make_game("10H 10C 6D 6S KC 5H")
    game.startRound(100)
    game.playerAction("hit")
    assert game.state == ROUND_OVER
    assert game.results[0].outcome == BUST
    assert len(game.dealer.hand.cards) == 2            # dealer did not hit on 16
    assert game.deck.cardsRemaining() == 1
    assert player.getBalance() == 900
    assert db.saved_hands[0]["payout"] == -100


@pytest.mark.boundary
def test_hit_to_exactly_21_auto_stands(make_game):
    """IT-04: reaching 21 by hitting finishes the hand automatically."""
    game, _, _ = make_game("10H 10C 5D 7S 6C")
    game.startRound(100)
    game.playerAction("hit")
    assert game.state == ROUND_OVER
    assert game.results[0].outcome == WIN


@pytest.mark.sunny
def test_dealer_hits_and_busts(make_game):
    """IT-05: dealer 16 hits a King and busts; player 18 wins."""
    game, player, _ = make_game("10H 10C 8D 6S KD")
    game.startRound(100)
    game.playerAction("stand")
    assert game.dealer.hand.isBust()
    assert game.results[0].outcome == WIN
    assert "busted" in game.results[0].explanation


@pytest.mark.sunny
def test_dealer_wins_on_higher_total(make_game):
    """IT-06: player 17 vs dealer 20 -> loss."""
    game, player, _ = make_game("10H 10C 7D QS")
    game.startRound(100)
    game.playerAction("stand")
    assert game.results[0].outcome == LOSS
    assert player.getBalance() == 900


@pytest.mark.sunny
def test_push_returns_bet(make_game):
    """IT-07: 18 vs 18 -> push, balance unchanged."""
    game, player, _ = make_game("10H 10C 8D 8S")
    game.startRound(100)
    game.playerAction("stand")
    assert game.results[0].outcome == PUSH
    assert player.getBalance() == 1000


# ---------- naturals ----------
@pytest.mark.sunny
def test_player_blackjack_pays_3_to_2(make_game):
    """IT-08: player natural ends the round immediately and pays 3:2."""
    game, player, _ = make_game("AH 10C KD 7S")
    game.startRound(100)
    assert game.state == ROUND_OVER
    assert game.results[0].outcome == BLACKJACK
    assert player.getBalance() == 1150


@pytest.mark.sunny
def test_dealer_blackjack_ends_round(make_game):
    """IT-09: dealer natural -> player loses before acting."""
    game, player, _ = make_game("10H AC 9D KS")
    game.startRound(100)
    assert game.state == ROUND_OVER
    assert game.results[0].outcome == LOSS
    assert all(c.faceUp for c in game.dealer.hand.cards)
    assert player.getBalance() == 900


@pytest.mark.boundary
def test_both_blackjack_push(make_game):
    """IT-10: both naturals -> push."""
    game, player, _ = make_game("AH AC KD QS")
    game.startRound(100)
    assert game.results[0].outcome == PUSH
    assert player.getBalance() == 1000


# ---------- double down ----------
@pytest.mark.sunny
def test_double_down_win(make_game):
    """IT-11: 11 doubles, draws exactly one card (10 -> 21), bet doubled, paid 1:1 on 200."""
    game, player, db = make_game("5H 10C 6D 7S 10D 2C")
    game.startRound(100)
    assert game.playerAction("double")
    hand = game.results[0].hand
    assert len(hand.cards) == 3 and hand.bet == 200 and hand.isDoubled
    assert game.results[0].outcome == WIN
    assert player.getBalance() == 1200
    assert db.saved_hands[0]["actions"] == ["double"]


@pytest.mark.rainy
def test_double_after_hit_blocked(make_game):
    """IT-12: doubling after hitting is rejected and nothing changes."""
    game, player, _ = make_game("5H 10C 3D 7S 2C 9C")
    game.startRound(100)
    game.playerAction("hit")
    balance = player.getBalance()
    assert not game.playerAction("double")
    assert "first two cards" in game.lastError
    assert player.getBalance() == balance and game.state == PLAYER_TURN


@pytest.mark.rainy
def test_double_without_enough_chips_blocked(make_game):
    """IT-13: can't double when the remaining balance is less than the bet."""
    game, _, _ = make_game("5H 10C 6D 7S 10D", balance=150)
    game.startRound(100)
    assert not game.playerAction("double")
    assert "Not enough chips" in game.lastError


@pytest.mark.boundary
def test_double_with_exactly_enough_chips(make_game):
    """IT-14: remaining balance == bet -> double allowed, balance goes to 0 during the hand."""
    game, player, _ = make_game("5H 10C 6D 7S 2D", balance=100)
    game.startRound(50)
    assert game.playerAction("double")
    assert game.results[0].outcome == LOSS                # 13 vs 17
    assert player.getBalance() == 0


# ---------- split ----------
@pytest.mark.sunny
def test_split_pair_plays_two_hands(make_game):
    """IT-15: 8-8 split, each hand gets a card, played in order, both paid."""
    game, player, db = make_game("8H 10C 8D 7S 3C 10D KH")
    game.startRound(100)
    assert game.playerAction("split")
    assert player.getBalance() == 800                       # second bet placed
    assert len(game.hands) == 2 and game.activeHandIndex == 0
    game.playerAction("hit")                                # hand 1: 8+3+K = 21, auto-stands
    assert game.activeHandIndex == 1
    game.playerAction("stand")                              # hand 2: 8+10 = 18
    assert [r.outcome for r in game.results] == [WIN, WIN]
    assert player.getBalance() == 1200
    assert len(db.saved_hands) == 2 and len(db.balance_saves) == 1


@pytest.mark.rainy
def test_split_non_pair_blocked(make_game):
    """IT-16: 8-9 can't be split."""
    game, _, _ = make_game("8H 10C 9D 7S")
    game.startRound(100)
    assert not game.playerAction("split")
    assert "pair" in game.lastError


@pytest.mark.rainy
def test_only_one_split_per_round(make_game):
    """IT-17: drawing another 8 after a split can't be split again."""
    game, _, _ = make_game("8H 10C 8D 7S 8C 2D")
    game.startRound(100)
    game.playerAction("split")
    assert not game.playerAction("split")


@pytest.mark.boundary
def test_split_aces_one_card_each_no_blackjack(make_game):
    """IT-18: split aces get one card each and stand; A+K after a split is 21 paid 1:1, not 3:2."""
    game, player, _ = make_game("AH 10C AD 7S KD 9C")
    game.startRound(100)
    game.playerAction("split")
    assert game.state == ROUND_OVER
    assert [r.outcome for r in game.results] == [WIN, WIN]
    assert player.getBalance() == 1200


@pytest.mark.rainy
def test_split_without_enough_chips_blocked(make_game):
    """IT-19: can't split when the balance can't cover the second bet."""
    game, _, _ = make_game("8H 10C 8D 7S", balance=100)
    game.startRound(100)
    assert not game.playerAction("split")


# ---------- betting and round state ----------
@pytest.mark.rainy
def test_bet_over_balance_does_not_deal(make_game):
    """IT-20: rejected bet -> no cards dealt, balance unchanged, still betting."""
    game, player, db = make_game("10H 10C 9D 8S", balance=1000)
    assert not game.startRound(1500)
    assert player.getBalance() == 1000
    assert game.deck.cardsRemaining() == 4
    assert game.state == BETTING and db.saved_hands == []


@pytest.mark.boundary
def test_bet_whole_balance_and_lose_then_cannot_bet(make_game):
    """IT-21: all-in loss -> balance 0 -> next bet rejected (FR2)."""
    game, player, _ = make_game("10H 10C 7D QS", balance=100)
    assert game.startRound(100)
    game.playerAction("stand")
    assert player.getBalance() == 0
    assert not game.startRound(1)


@pytest.mark.rainy
def test_new_bet_during_round_blocked(make_game):
    """IT-22: can't start a round while one is in progress."""
    game, _, _ = make_game("10H 10C 7D 8S")
    game.startRound(100)
    assert not game.startRound(100)
    assert "in progress" in game.lastError


@pytest.mark.rainy
def test_action_after_round_over_blocked(make_game):
    """IT-23: actions after the round ends are rejected."""
    game, _, _ = make_game("10H 10C 9D 8S")
    game.startRound(100)
    game.playerAction("stand")
    assert not game.playerAction("hit")


@pytest.mark.sunny
def test_available_actions(make_game):
    """IT-24: GUI button state: all four on a fresh pair, only hit/stand after a hit."""
    game, _, _ = make_game("8H 10C 8D 7S 2C 9H")
    game.startRound(100)
    assert game.availableActions() == ["hit", "stand", "double", "split"]
    game.playerAction("hit")
    assert game.availableActions() == ["hit", "stand"]


@pytest.mark.sunny
def test_dealer_hole_card_hidden_during_player_turn(make_game):
    """IT-25: dealer's second card is face down until the dealer plays."""
    game, _, _ = make_game("10H 10C 7D 8S")
    game.startRound(100)
    assert game.dealer.hand.cards[1].faceUp is False
    assert game.dealer.hand.visibleValue() == 10
    game.playerAction("stand")
    assert game.dealer.hand.cards[1].faceUp is True


# ---------- many rounds with a real shuffled deck ----------
@pytest.mark.sunny
def test_random_play_keeps_chip_accounting_consistent(factory):
    """IT-26: 2,000 rounds with a shuffled deck and random legal actions.
    Balance always equals start + sum of saved payouts, every hand is saved,
    the balance is saved once per round, and the deck reshuffles without errors."""
    player = PlayerStub(chipBalance=1_000_000)
    db = DatabaseManagerStub()
    game = factory.create_game(player, db, deck_kwargs={"rng": random.Random(7)})
    rng = random.Random(99)
    rounds = 0

    for _ in range(2000):
        assert game.startRound(rng.choice([25, 50, 100]))
        rounds += 1
        while game.state == PLAYER_TURN:
            assert game.playerAction(rng.choice(game.availableActions()))
        assert game.state == ROUND_OVER
        for r in game.results:
            assert r.outcome in (WIN, LOSS, PUSH, BUST, BLACKJACK)
            assert not (r.outcome == WIN and r.hand.isBust())

    assert player.getBalance() == 1_000_000 + sum(h["payout"] for h in db.saved_hands)
    assert len(db.balance_saves) == rounds
    assert len(db.saved_hands) >= rounds
