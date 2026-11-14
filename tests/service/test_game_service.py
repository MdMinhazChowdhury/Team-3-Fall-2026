"""Service (API) testing: the game has no web API, so Game's public methods are the service the GUI
calls. These tests check every call's return type, state changes, and error handling."""
import random

import pytest

from blackjack.game import ACTIONS, BETTING, BLACKJACK, BUST, LOSS, PLAYER_TURN, PUSH, ROUND_OVER, WIN, Game
from stubs import DatabaseManagerStub, PlayerStub


@pytest.mark.sunny
def test_state_transitions(make_game):
    """SV-01: betting -> player_turn (after startRound) -> round_over (after the last action) ->
    player_turn again on the next bet."""
    game, _, _ = make_game("10H 10C 9D 8S 10D 10S 7C 8H")
    assert game.state == BETTING
    assert game.startRound(10) and game.state == PLAYER_TURN
    assert game.playerAction("stand") and game.state == ROUND_OVER
    assert game.startRound(10) and game.state == PLAYER_TURN


@pytest.mark.sunny
def test_return_types(make_game):
    """SV-02: actions return bool, availableActions() returns a list of action names, resolveRound()
    returns a list of outcomes, getRules() returns text, lastError is a string."""
    game, _, _ = make_game("10H 10C 2D 7S 6C")
    assert game.startRound(10) is True
    assert isinstance(game.availableActions(), list)
    assert set(game.availableActions()) <= set(ACTIONS)
    assert game.playerAction("hit") is True
    assert game.playerAction("fly") is False
    assert isinstance(game.lastError, str)
    assert isinstance(Game.getRules(), str)
    game.playerAction("stand")
    assert isinstance(game.resolveRound(), list)


def _setup(make_game, name):
    if name == "action_before_round":
        g = make_game("10H 10C 9D 8S")
        return g, lambda game: game.playerAction("hit")
    if name == "unknown_action":
        g = make_game("10H 10C 9D 8S"); g[0].startRound(10)
        return g, lambda game: game.playerAction("surrender")
    if name == "double_after_hit":
        g = make_game("5H 10C 3D 7S 2C 9C"); g[0].startRound(10); g[0].playerAction("hit")
        return g, lambda game: game.playerAction("double")
    if name == "split_non_pair":
        g = make_game("8H 10C 9D 7S"); g[0].startRound(10)
        return g, lambda game: game.playerAction("split")
    if name == "bet_over_balance":
        g = make_game("10H 10C 9D 8S", balance=50)
        return g, lambda game: game.startRound(51)
    if name == "bet_during_round":
        g = make_game("10H 10C 9D 8S"); g[0].startRound(10)
        return g, lambda game: game.startRound(10)
    if name == "action_after_round":
        g = make_game("10H 10C 9D 8S"); g[0].startRound(10); g[0].playerAction("stand")
        return g, lambda game: game.playerAction("hit")
    raise ValueError(name)


@pytest.mark.rainy
@pytest.mark.parametrize("case", ["action_before_round", "unknown_action", "double_after_hit",
                                  "split_non_pair", "bet_over_balance", "bet_during_round",
                                  "action_after_round"])
def test_rejected_calls_change_nothing(make_game, snapshot, case):
    """SV-03: each illegal call returns False, sets a readable lastError, and leaves balance, deck,
    hands, and state unchanged."""
    (game, player, _), call = _setup(make_game, case)
    before = snapshot(game, player)
    assert call(game) is False
    assert game.lastError.strip()
    assert snapshot(game, player) == before


@pytest.mark.sunny
def test_success_clears_error(make_game):
    """SV-04: a successful call clears the previous error message."""
    game, _, _ = make_game("10H 10C 2D 7S 6C")
    game.startRound(10)
    game.playerAction("fly")
    assert game.lastError
    game.playerAction("hit")
    assert game.lastError == ""


@pytest.mark.boundary
def test_available_actions_match_what_works(factory):
    """SV-05: over 1,500 random rounds, every action listed by availableActions() succeeds and every
    action not listed is rejected (so GUI buttons never lie)."""
    rng = random.Random(61)
    player = PlayerStub(chipBalance=10**7)
    for _ in range(1_500):
        game = factory.create_game(player, DatabaseManagerStub(), deck_kwargs={"rng": rng})
        game.startRound(rng.choice([10, 100]))
        while game.state == PLAYER_TURN:
            listed = game.availableActions()
            for action in set(ACTIONS) - set(listed):
                assert not game.validateAction(action, record_error=False)
            assert game.playerAction(rng.choice(listed))


@pytest.mark.sunny
def test_round_results_well_formed(factory):
    """SV-06: every RoundResult has a known outcome, an int payout matching the outcome, and a
    non-empty explanation."""
    rng = random.Random(62)
    game = factory.create_game(PlayerStub(chipBalance=10**7), DatabaseManagerStub(), deck_kwargs={"rng": rng})
    for _ in range(1_000):
        game.startRound(20)
        while game.state == PLAYER_TURN:
            game.playerAction(rng.choice(game.availableActions()))
        for r in game.results:
            assert r.outcome in (WIN, LOSS, PUSH, BUST, BLACKJACK)
            assert isinstance(r.payout, int) and r.explanation
            sign = {WIN: 1, BLACKJACK: 1, PUSH: 0, LOSS: -1, BUST: -1}[r.outcome]
            assert (r.payout > 0) - (r.payout < 0) == sign
