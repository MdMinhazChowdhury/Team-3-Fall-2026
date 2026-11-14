"""NFR5 Reliability: balance and hand history saved after every round; at most the round in
progress may be lost. Database errors must not crash or undo a round."""
import random
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

from blackjack.game import ROUND_OVER
from helpers import play_random_round
from sqlite_db import SQLiteDatabase
from stubs import DatabaseManagerStub, PlayerStub

ROOT = Path(__file__).resolve().parents[2]


class FlakyDB(DatabaseManagerStub):
    """Stub that fails on chosen calls. fail_hands / fail_balance: call numbers (1-based) that fail."""
    def __init__(self, fail_hands=(), fail_balance=(), return_false=False):
        super().__init__()
        self.fail_hands, self.fail_balance = set(fail_hands), set(fail_balance)
        self.return_false = return_false
        self.down = False                 # True: every saveHand fails
        self.hand_calls = self.balance_calls = 0

    def saveHand(self, player, hand, outcome, payout):
        self.hand_calls += 1
        if self.down or self.hand_calls in self.fail_hands:
            if self.return_false:
                return False
            raise ConnectionError("database unavailable")
        return super().saveHand(player, hand, outcome, payout)

    def updateBalance(self, player):
        self.balance_calls += 1
        if self.balance_calls in self.fail_balance:
            raise ConnectionError("database unavailable")
        super().updateBalance(player)


def _flaky_game(factory, codes, db, balance=1000):
    player = PlayerStub(chipBalance=balance)
    game = factory.create_game(player, db, deck_type="stacked",
                               deck_kwargs={"cards": factory.create_cards(codes)}, reshuffle_threshold=0)
    return game, player


@pytest.mark.reliability
@pytest.mark.sunny
def test_every_round_saved(factory, tmp_path):
    """RL-01: after each of 200 rounds, the SQLite file holds every hand so far and the current balance."""
    db = SQLiteDatabase(tmp_path / "game.db")
    player = PlayerStub(chipBalance=100_000)
    game = factory.create_game(player, db, deck_kwargs={"rng": random.Random(11)})
    rng, hands_so_far = random.Random(12), 0
    for _ in range(200):
        play_random_round(game, rng)
        hands_so_far += len(game.hands)
        assert db.getBalance("tester") == player.getBalance()
        assert len(db.getHands("tester")) == hands_so_far
    assert game.saveErrors == [] and game.pendingSaves == []


CRASH_SCRIPT = textwrap.dedent("""
    import os, random, sys
    sys.path[:0] = [{src!r}, {tests!r}]
    from blackjack.factory import GameFactory
    from sqlite_db import SQLiteDatabase
    from stubs import PlayerStub
    from helpers import play_random_round
    db = SQLiteDatabase({db!r})
    player = PlayerStub(chipBalance=10_000)
    game = GameFactory().create_game(player, db, deck_kwargs={{"rng": random.Random(21)}})
    rng = random.Random(22)
    for _ in range({rounds}):
        play_random_round(game, rng)
    balance_after_last_round = player.getBalance()
    if {mid_round}:
        while True:                   # start rounds until one is in progress (skip naturals)
            balance_after_last_round = player.getBalance()
            game.startRound(100)
            if game.state == "player_turn":
                break
    print(balance_after_last_round, flush=True)
    os._exit(1)                       # hard crash: no cleanup, no further saves
""")


def _crash(tmp_path, rounds, mid_round):
    db_path = tmp_path / "crash.db"
    script = CRASH_SCRIPT.format(src=str(ROOT / "src"), tests=str(ROOT / "tests"),
                                 db=str(db_path), rounds=rounds, mid_round=mid_round)
    out = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, timeout=60)
    assert out.returncode == 1, out.stderr
    balance_before_crash = int(out.stdout.split()[0])
    return SQLiteDatabase(db_path), balance_before_crash


@pytest.mark.reliability
@pytest.mark.sunny
def test_crash_mid_round_loses_only_that_round(tmp_path):
    """RL-02: the program is killed (os._exit) with a bet placed and a round in progress after 25+ rounds.
    On restart the file has the balance from the end of the last finished round (the unfinished bet
    is not saved); only the round in progress is lost."""
    db, balance_after_last_round = _crash(tmp_path, rounds=25, mid_round=True)
    assert db.getBalance("tester") == balance_after_last_round
    assert len(db.getHands("tester")) >= 25


@pytest.mark.reliability
@pytest.mark.boundary
def test_crash_between_rounds_loses_nothing(tmp_path):
    """RL-03: killed right after a round finishes: saved balance matches exactly, nothing lost."""
    db, balance = _crash(tmp_path, rounds=10, mid_round=False)
    assert db.getBalance("tester") == balance
    assert len(db.getHands("tester")) >= 10


@pytest.mark.reliability
@pytest.mark.rainy
def test_save_hand_error_does_not_crash_round(factory):
    """RL-04: saveHand raises -> round still finishes and pays out, the error is reported in
    saveErrors, and the hand is kept in pendingSaves."""
    db = FlakyDB(fail_hands={1})
    game, player = _flaky_game(factory, "10H 10C 9D 8S", db)
    game.startRound(100)
    assert game.playerAction("stand")
    assert game.state == ROUND_OVER and player.getBalance() == 1100
    assert len(game.saveErrors) == 1 and "database unavailable" in game.saveErrors[0]
    assert len(game.pendingSaves) == 1 and db.saved_hands == []
    assert db.balance_saves == [1100]


@pytest.mark.reliability
@pytest.mark.sunny
def test_failed_hand_saved_next_round(factory):
    """RL-05: a hand that failed to save is saved at the end of the next round, in order."""
    db = FlakyDB(fail_hands={1})
    game, _ = _flaky_game(factory, "10H 10C 9D 8S 10S 10D 7C QS", db)
    game.startRound(100); game.playerAction("stand")      # round 1: save fails
    game.startRound(50); game.playerAction("stand")       # round 2: both saved
    assert [h["bet"] for h in db.saved_hands] == [100, 50]
    assert game.pendingSaves == [] and game.saveErrors == []


@pytest.mark.reliability
@pytest.mark.rainy
def test_balance_save_error_reported_then_recovers(factory):
    """RL-06: updateBalance raises -> error reported, round not affected; the next round saves
    the correct current balance."""
    db = FlakyDB(fail_balance={1})
    game, player = _flaky_game(factory, "10H 10C 9D 8S 10S 10D 7C QS", db)
    game.startRound(100); game.playerAction("stand")
    assert game.saveErrors and db.balance_saves == []
    game.startRound(50); game.playerAction("stand")
    assert db.balance_saves == [player.getBalance()] == [1050]


@pytest.mark.reliability
@pytest.mark.rainy
def test_save_returning_false_counts_as_failure(factory):
    """RL-07: saveHand returning False (not raising) is also treated as a failed save."""
    db = FlakyDB(fail_hands={1}, return_false=True)
    game, _ = _flaky_game(factory, "10H 10C 9D 8S", db)
    game.startRound(100); game.playerAction("stand")
    assert game.saveErrors and len(game.pendingSaves) == 1


@pytest.mark.reliability
@pytest.mark.boundary
def test_long_outage_then_recovery(factory):
    """RL-08: database down for 30 rounds, then back: every hand is saved exactly once, in order."""
    db = FlakyDB()
    db.down = True
    player = PlayerStub(chipBalance=100_000)
    game = factory.create_game(player, db, deck_kwargs={"rng": random.Random(31)})
    rng, all_hands = random.Random(32), []
    for rnd in range(60):
        if rnd == 30:
            db.down = False                           # database comes back
        play_random_round(game, rng)
        all_hands += [r.hand for r in game.results]
    assert game.pendingSaves == []
    assert [h["bet"] for h in db.saved_hands] == [h.bet for h in all_hands]
    assert player.getBalance() == 100_000 + sum(h["payout"] for h in db.saved_hands)
