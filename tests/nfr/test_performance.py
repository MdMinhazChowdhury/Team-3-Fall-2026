"""NFR3 Performance: dealer actions and round results within 1 second of the player's last action.

Each Game call is timed with time.perf_counter(). The GUI shows results right after the call
returns, so the call time is the logic's share of the 1-second budget.
"""
import random
import time
import tracemalloc

import pytest

from blackjack.game import PLAYER_TURN, ROUND_OVER
from helpers import LeanPlayer, NullDB, percentile, play_random_round
from sqlite_db import SQLiteDatabase
from stubs import DatabaseManagerStub, PlayerStub

NFR3_LIMIT = 1.0   # seconds


@pytest.mark.performance
@pytest.mark.sunny
def test_round_call_latency_stub_db(factory):
    """PT-01: 2,000 random rounds (stub DB). Every call, including the one that ends the round and
    runs the dealer, finishes under 1 s; 99th percentile under 10 ms."""
    game = factory.create_game(PlayerStub(chipBalance=10**9), DatabaseManagerStub(),
                               deck_kwargs={"rng": random.Random(1)})
    rng, timings = random.Random(2), []
    for _ in range(2000):
        play_random_round(game, rng, timings=timings)
    assert max(timings) < NFR3_LIMIT
    assert percentile(timings, 99) < 0.010


@pytest.mark.performance
@pytest.mark.sunny
def test_round_call_latency_sqlite_db(factory, tmp_path):
    """PT-02: 500 rounds saving to a real SQLite file. Slowest call (including disk writes)
    is under 1 s."""
    db = SQLiteDatabase(tmp_path / "perf.db")
    game = factory.create_game(PlayerStub(chipBalance=10**9), db, deck_kwargs={"rng": random.Random(3)})
    rng, timings = random.Random(4), []
    for _ in range(500):
        play_random_round(game, rng, timings=timings)
    db.close()
    assert max(timings) < NFR3_LIMIT


@pytest.mark.performance
@pytest.mark.boundary
def test_longest_dealer_turn(make_game):
    """PT-03: worst-case dealer turn (dealer starts at soft 12 from two aces and draws small cards
    to 17). Standing to round result takes under 1 s."""
    game, _, _ = make_game("10H AC 10D AS 2C 2D AH 2H 2S 3C")
    game.startRound(100)
    start = time.perf_counter()
    game.playerAction("stand")
    elapsed = time.perf_counter() - start
    assert game.state == ROUND_OVER and len(game.dealer.hand.cards) >= 4
    assert elapsed < NFR3_LIMIT


@pytest.mark.performance
@pytest.mark.boundary
def test_stability_20000_rounds(factory):
    """PT-04: 20,000 rounds back to back: no errors, memory does not grow (under 1 MB growth
    between round 2,000 and round 20,000), and total time under 20 s."""
    game = factory.create_game(LeanPlayer(), NullDB(), deck_kwargs={"rng": random.Random(5)})
    rng = random.Random(6)
    start = time.perf_counter()
    tracemalloc.start()
    for i in range(20_000):
        play_random_round(game, rng)
        if i == 1_999:
            baseline, _ = tracemalloc.get_traced_memory()
    current, _ = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    assert current - baseline < 1_000_000
    assert time.perf_counter() - start < 20
    assert game.state == ROUND_OVER
