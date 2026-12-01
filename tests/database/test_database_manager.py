"""Database tests against the real DatabaseManager (FR4, FR10, NFR5) - Phase 3.

Same checks as the Sprint 2 SQLite test double, now run on the real class, plus users,
settings, admin log, and the single-transaction save."""
import sqlite3

import pytest

from blackjack import DatabaseManager, GameFactory, User
from blackjack.accounts import Stats


@pytest.fixture
def db(tmp_path):
    d = DatabaseManager(tmp_path / "bj.db")
    yield d
    d.close()


@pytest.fixture
def player(db):
    User.register(db, "tyler", "blackjack1")
    return User.login(db, "tyler", "blackjack1")[0]


def play(db, player, codes, bet, *actions):
    f = GameFactory()
    game = f.create_game(player, db, deck_type="stacked", deck_kwargs={"cards": f.create_cards(codes)},
                         reshuffle_threshold=0)
    assert game.startRound(bet)
    for a in actions:
        assert game.playerAction(a), game.lastError
    assert game.state == "round_over"
    return game


@pytest.mark.sunny
def test_DM01_user_create_read_update(db, player):
    """DM-01: user row created on register, read back by getUser, updated by saveUser."""
    player.settings = {"card_back": "Red", "table_color": "Blue"}
    player.chipBalance = 777
    db.saveUser(player)
    again = db.getUser("TYLER")                       # usernames are case-insensitive
    assert again.username == "tyler" and again.getBalance() == 777
    assert again.settings == {"card_back": "Red", "table_color": "Blue"}


@pytest.mark.sunny
def test_DM02_hand_saved_with_cards_actions_and_dealer_cards(db, player):
    """DM-02: a finished hand stores bet, both hands' cards, actions, outcome, payout (FR10)."""
    play(db, player, "10H 9S 6D 7C 5S 8C", 100, "hit")
    (row,) = db.getHandHistory(player)
    assert row["player_cards"] == "10H 6D 5S" and row["dealer_cards"] == "9S 7C 8C"
    assert (row["bet"], row["actions"], row["outcome"], row["payout"]) == (100, "hit", "win", 100)


@pytest.mark.sunny
def test_DM03_balance_saved_after_round(db, player):
    """DM-03: stored balance equals the in-memory balance once the round ends (NFR5)."""
    play(db, player, "10H 9S 6D 7C 5S 8C", 100, "hit")
    assert db.getUser("tyler").getBalance() == player.getBalance() == 1100


@pytest.mark.sunny
def test_DM04_history_newest_first_and_limit(db, player):
    """DM-04: getHandHistory returns the newest hand first; limit caps the rows."""
    play(db, player, "10H 9S 6D 7C 5S 8C", 100, "hit")      # win
    play(db, player, "10H 9S 6D 10C", 50, "stand")          # loss
    rows = db.getHandHistory(player)
    assert [r["outcome"] for r in rows] == ["loss", "win"]
    assert len(db.getHandHistory(player, limit=1)) == 1


@pytest.mark.sunny
def test_DM05_stats_computed_from_history(db, player):
    """DM-05: getStats matches the hands saved (FR10)."""
    play(db, player, "10H 9S 6D 7C 5S 8C", 100, "hit")      # win +100
    play(db, player, "10H 9S 6D 10C", 50, "stand")          # loss -50
    play(db, player, "AS KD QH 9C", 100)                    # blackjack +150
    s = db.getStats(player)
    assert (s.handsPlayed, s.wins, s.losses, s.blackjacks, s.netChips) == (3, 2, 1, 1, 200)
    assert s.getWinRate() == pytest.approx(2 / 3)


@pytest.mark.boundary
def test_DM06_stats_with_no_hands(db, player):
    """DM-06: a new player has all-zero stats (no division by zero)."""
    s = db.getStats(player)
    assert isinstance(s, Stats) and s.handsPlayed == 0 and s.getWinRate() == 0.0
    assert db.getExtraStats(player)["avg_bet"] == 0


@pytest.mark.reliability
@pytest.mark.rainy
def test_DM07_hand_and_balance_saved_in_one_transaction(db, player):
    """DM-07: if the hand insert fails, the balance update is rolled back too."""
    play(db, player, "10H 9S 6D 7C 5S 8C", 100, "hit")      # stored balance 1100
    hand = db.getHandHistory(player)
    player.chipBalance = 99999
    fake = GameFactory().create_hand(bet=10)
    with pytest.raises(sqlite3.IntegrityError):
        db.saveHand(player, fake, "not-an-outcome", 0)      # CHECK constraint fails
    assert db.getUser("tyler").getBalance() == 1100
    assert db.getHandHistory(player) == hand


@pytest.mark.reliability
@pytest.mark.sunny
def test_DM08_data_survives_reopen(tmp_path):
    """DM-08: closing and reopening the file keeps users, balance, and history (O3)."""
    path = tmp_path / "persist.db"
    db = DatabaseManager(path)
    User.register(db, "tyler", "blackjack1")
    p = User.login(db, "tyler", "blackjack1")[0]
    play(db, p, "10H 9S 6D 7C 5S 8C", 100, "hit")
    db.close()
    db2 = DatabaseManager(path)
    p2, _ = User.login(db2, "tyler", "blackjack1")
    assert p2.getBalance() == 1100 and p2.stats.handsPlayed == 1 and len(db2.getHandHistory(p2)) == 1
    db2.close()


@pytest.mark.security
@pytest.mark.rainy
def test_DM09_sql_in_username_is_just_text(db):
    """DM-09: parameterized queries - SQL in a lookup is treated as text, tables survive."""
    assert db.getUser("x' OR '1'='1") is None
    assert db.getUser("tyler'; DROP TABLE users;--") is None
    tables = {r[0] for r in db.connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"users", "hands", "admin_log"} <= tables


@pytest.mark.rainy
def test_DM10_negative_balance_rejected_by_schema(db, player):
    """DM-10: the balance column can't hold a negative number."""
    player.chipBalance = -5
    with pytest.raises(sqlite3.IntegrityError):
        db.saveUser(player)


@pytest.mark.sunny
def test_DM11_split_saves_two_rows_with_own_bets(db, player):
    """DM-11: a split round saves one row per hand; the doubled hand stores the doubled bet."""
    play(db, player, "8H 10D 8S 7H 3C 10S 10C", 50, "split", "double", "stand")
    rows = db.getHandHistory(player)
    assert sorted(r["bet"] for r in rows) == [50, 100]
    assert all("split" in r["actions"] for r in rows)


@pytest.mark.sunny
def test_DM12_deleting_user_deletes_their_hands_only(db, player):
    """DM-12: [Delete] removing an account cascades to its hands, other players untouched."""
    User.register(db, "other", "blackjack1")
    other = User.login(db, "other", "blackjack1")[0]
    play(db, player, "10H 9S 6D 10C", 50, "stand")
    play(db, other, "10H 9S 6D 10C", 50, "stand")
    with db.connection:
        db.connection.execute("DELETE FROM users WHERE username = ?", ("tyler",))
    assert db.getHandHistory(player) == [] and len(db.getHandHistory(other)) == 1
