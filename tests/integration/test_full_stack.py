"""Integration with the real classes (no stubs): User/Player + DatabaseManager + Game - Phase 3."""
import random
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

from blackjack import DatabaseManager, GameFactory, User

SRC = Path(__file__).resolve().parents[2] / "src"


@pytest.fixture
def session(tmp_path):
    db = DatabaseManager(tmp_path / "bj.db")
    User.register(db, "tyler", "blackjack1")
    player = User.login(db, "tyler", "blackjack1")[0]
    yield db, player
    db.close()


@pytest.mark.sunny
def test_FS01_register_login_play_logout_login(session):
    """FS-01: balance and stats carry over a logout/login after a real round."""
    db, player = session
    f = GameFactory()
    game = f.create_game(player, db, deck_type="stacked",
                         deck_kwargs={"cards": f.create_cards("10H 9S 6D 7C 5S 8C")}, reshuffle_threshold=0)
    game.startRound(100)
    game.playerAction("hit")
    assert player.stats.handsPlayed == 1
    player.logout()
    again = User.login(db, "tyler", "blackjack1")[0]
    assert again.getBalance() == 1100 and again.stats.wins == 1 and again.stats.netChips == 100


@pytest.mark.sunny
def test_FS02_random_rounds_keep_db_and_memory_in_sync(session):
    """FS-02: 300 random rounds with the real classes; after each, the stored balance, the
    in-memory balance, and 1000 + sum of stored payouts all agree."""
    db, player = session
    game = GameFactory().create_game(player, db)
    rng = random.Random(7)
    for _ in range(300):
        if player.getBalance() < 10:
            break
        assert game.startRound(min(rng.choice([10, 25, 50]), player.getBalance()))
        while game.state == "player_turn":
            assert game.playerAction(rng.choice(game.availableActions()))
        assert not game.saveErrors
        stored = db.getUser("tyler").getBalance()
        total = sum(r["payout"] for r in db.getHandHistory(player))
        assert stored == player.getBalance() == 1000 + total


@pytest.mark.sunny
def test_FS03_memory_stats_match_db_stats(session):
    """FS-03: Player.stats updated by Game equals the stats recomputed from the database."""
    db, player = session
    game = GameFactory().create_game(player, db)
    for _ in range(100):
        if player.getBalance() < 10:
            break
        game.startRound(10)
        while game.state == "player_turn":
            game.playerAction("stand")
    s, d = player.stats, db.getStats(player)
    assert (s.handsPlayed, s.wins, s.losses, s.pushes, s.netChips) == \
           (d.handsPlayed, d.wins, d.losses, d.pushes, d.netChips)


@pytest.mark.reliability
@pytest.mark.boundary
def test_FS04_crash_mid_round_loses_only_that_round(tmp_path):
    """FS-04 (NFR5): process killed mid-round with the real DatabaseManager. After restart the
    balance is the one from the end of the last finished round and every finished hand is saved."""
    path = tmp_path / "crash.db"
    script = textwrap.dedent(f"""
        import os, sys
        sys.path.insert(0, {str(SRC)!r})
        from blackjack import DatabaseManager, GameFactory, User
        db = DatabaseManager({str(path)!r})
        User.register(db, "tyler", "blackjack1")
        p = User.login(db, "tyler", "blackjack1")[0]
        g = GameFactory().create_game(p, db)
        done = 0
        while done < 20:
            g.startRound(10)
            while g.state == "player_turn":
                g.playerAction("stand")
            done += 1
        print(p.getBalance(), len(db.getHandHistory(p)), flush=True)
        g.startRound(10)            # bet placed, round in progress
        os._exit(1)                 # simulated crash
    """)
    out = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True)
    balance, hands = map(int, out.stdout.split())
    db = DatabaseManager(path)
    p = User.login(db, "tyler", "blackjack1")[0]
    assert p.getBalance() == balance and len(db.getHandHistory(p)) == hands
    db.close()


@pytest.mark.rainy
def test_FS05_broke_player_cannot_bet(session):
    """FS-05 (FR2): with a 0 balance the real Player can't start a round."""
    db, player = session
    player.chipBalance = 0
    db.saveUser(player)
    game = GameFactory().create_game(player, db)
    assert not game.startRound(25) and "exceeds your balance" in game.lastError
