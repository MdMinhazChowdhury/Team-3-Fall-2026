"""Security testing of the game logic: tampered input, calls that skip the rules, double payouts,
card integrity, and shuffle predictability. (NFR4 password security belongs to Person B.)"""
import random

import pytest

from blackjack.deck import Deck
from blackjack.game import ACTIONS, PLAYER_TURN, ROUND_OVER
from helpers import cards_on_table, play_random_round
from stubs import DatabaseManagerStub, PlayerStub


@pytest.mark.security
@pytest.mark.rainy
@pytest.mark.parametrize("bet", [10**30, -1, -10**30, 0, 1.5, float("nan"), float("inf"), "100",
                                 None, True, [100], b"100", 100.0])
def test_tampered_bets_rejected(make_game, snapshot, bet):
    """SC-01: oversized, negative, fractional, NaN, infinite, string, bytes, list, bool and float bets
    are rejected and change nothing."""
    game, player, _ = make_game("10H 10C 9D 8S", balance=500)
    before = snapshot(game, player)
    assert not game.startRound(bet)
    assert game.lastError
    assert snapshot(game, player) == before


@pytest.mark.security
@pytest.mark.regression
@pytest.mark.rainy
def test_direct_double_down_cannot_skip_balance_check(make_game, snapshot):
    """SC-02 (defect D1): calling doubleDown() directly with too few chips is rejected. Before the fix
    the bet doubled without being paid for, giving free chips."""
    game, player, _ = make_game("5H 10C 6D 7S 10D", balance=150)
    game.startRound(100)
    before = snapshot(game, player)
    assert game.doubleDown(game.activeHand()) is False
    assert "Not enough chips" in game.lastError
    assert snapshot(game, player) == before


@pytest.mark.security
@pytest.mark.regression
@pytest.mark.rainy
def test_direct_split_cannot_skip_rules(make_game, snapshot):
    """SC-03 (defect D1): calling split() directly on a non-pair, or without chips, is rejected."""
    game, player, _ = make_game("8H 10C 9D 7S")
    game.startRound(100)
    before = snapshot(game, player)
    assert game.split(game.activeHand()) is False
    assert snapshot(game, player) == before

    game, player, _ = make_game("8H 10C 8D 7S", balance=100)
    game.startRound(100)
    before = snapshot(game, player)
    assert game.split() is False
    assert snapshot(game, player) == before


@pytest.mark.security
@pytest.mark.regression
@pytest.mark.rainy
def test_direct_actions_on_wrong_hand_rejected(make_game, make_hand, snapshot):
    """SC-04 (defect D1): hit/stand/double on a hand that isn't in play (a made-up hand, or the first
    split hand after it finished) are rejected."""
    game, player, _ = make_game("8H 10C 8D 7S 3C 9D 2H")
    game.startRound(100)
    fake = make_hand("AH KD", bet=1)
    before = snapshot(game, player)
    for call in (game.hit, game.stand, game.doubleDown):
        assert call(fake) is False
    assert snapshot(game, player) == before

    game.playerAction("split")
    game.playerAction("stand")                       # first split hand finished
    finished = game.hands[0]
    before = snapshot(game, player)
    assert game.hit(finished) is False
    assert snapshot(game, player) == before


@pytest.mark.security
@pytest.mark.regression
@pytest.mark.rainy
def test_resolve_round_twice_pays_once(make_game):
    """SC-05 (defect D2): calling resolveRound() again after the round ended doesn't pay again.
    Before the fix, every extra call paid the winnings again."""
    game, player, db = make_game("10H 10C 9D 8S")
    game.startRound(100)
    game.playerAction("stand")
    assert player.getBalance() == 1100
    assert game.resolveRound() == ["win"]
    assert player.getBalance() == 1100
    assert len(db.saved_hands) == 1 and len(player.stats.updates) == 1


@pytest.mark.security
@pytest.mark.regression
@pytest.mark.rainy
def test_resolve_round_mid_turn_rejected(make_game, snapshot):
    """SC-06 (defect D2): resolveRound() while the player is still deciding is rejected."""
    game, player, _ = make_game("10H 10C 2D 7S 6C")
    game.startRound(100)
    before = snapshot(game, player)
    game.resolveRound()
    assert game.lastError and snapshot(game, player) == before
    assert game.state == PLAYER_TURN


@pytest.mark.security
@pytest.mark.rainy
def test_fuzz_random_calls_keep_invariants(factory):
    """SC-07: 20,000 random calls (valid and invalid bets, real and fake actions, direct method calls,
    stray resolveRound calls). After every call: balance >= 0, balance = start + sum of saved
    payouts once a round ends, and no card appears twice on the table."""
    start = 5_000
    player, db = PlayerStub(chipBalance=start), DatabaseManagerStub()
    game = factory.create_game(player, db, deck_kwargs={"rng": random.Random(41)})
    rng = random.Random(42)
    bets = [-5, 0, 1, 10, 50, 100, 1000, 10**9, 2.5, "10", None]
    actions = list(ACTIONS) + ["surrender", "", "HIT", None, "stand "]
    for _ in range(20_000):
        roll = rng.random()
        if roll < 0.25:
            game.startRound(rng.choice(bets))
        elif roll < 0.85:
            game.playerAction(rng.choice(actions))
        elif roll < 0.95:
            rng.choice([game.hit, game.stand, game.doubleDown, game.split])()
        else:
            game.resolveRound()
        assert player.getBalance() >= 0
        table = cards_on_table(game)
        assert len(set(table)) == len(table)
        if game.state == ROUND_OVER:
            assert player.getBalance() == start + sum(h["payout"] for h in db.saved_hands)
        if player.getBalance() == 0:
            player.adjustBalance(start)
            start += start


@pytest.mark.security
@pytest.mark.boundary
def test_balance_never_negative_all_in(factory):
    """SC-08: 3,000 all-in rounds that double or split whenever allowed: balance never goes below 0
    and a broke player can't bet."""
    rng = random.Random(51)
    for _ in range(3_000):
        player = PlayerStub(chipBalance=rng.randint(1, 400))
        game = factory.create_game(player, DatabaseManagerStub(), deck_kwargs={"rng": rng})
        assert game.startRound(rng.randint(1, player.getBalance()))
        while game.state == PLAYER_TURN:
            options = game.availableActions()
            pick = next((a for a in ("split", "double") if a in options), rng.choice(options))
            assert game.playerAction(pick)
            assert player.getBalance() >= 0
        if player.getBalance() == 0:
            assert not game.startRound(1)


@pytest.mark.security
@pytest.mark.sunny
def test_shuffle_not_predictable():
    """SC-09: the default deck uses the OS random source (random.SystemRandom). Seeding Python's
    random module does not make the deck order repeat, and 200 new decks are all in different orders."""
    assert isinstance(Deck()._rng, random.SystemRandom)
    orders = set()
    for _ in range(200):
        random.seed(1234)
        deck = Deck()
        deck.shuffle()
        orders.add(tuple(deck.cards))
    assert len(orders) == 200


@pytest.mark.security
@pytest.mark.regression
@pytest.mark.boundary
def test_no_duplicate_cards_when_deck_runs_out(factory):
    """SC-10 (defect D3): when the deck runs out mid-round, the new deck leaves out the cards already
    on the table. Before the fix, 288 of 2,000 forced cases dealt a card that was already on the table."""
    for seed in range(2000):
        game = factory.create_game(PlayerStub(), DatabaseManagerStub(),
                                   deck_kwargs={"rng": random.Random(seed)}, reshuffle_threshold=0)
        for _ in range(50):
            game.deck.draw()                     # 2 cards left
        game.startRound(10)
        while game.state == PLAYER_TURN:
            game.playerAction("hit")
        table = cards_on_table(game)
        assert len(set(table)) == len(table)


@pytest.mark.security
@pytest.mark.boundary
def test_huge_balance_math_exact(make_game):
    """SC-11: very large balances and bets are paid exactly (Python ints don't overflow)."""
    big = 10**18 + 1
    game, player, _ = make_game("AH 10C KD 7S", balance=big)
    game.startRound(big)
    assert player.getBalance() == big + (big * 3) // 2      # bet returned + 3:2 winnings
