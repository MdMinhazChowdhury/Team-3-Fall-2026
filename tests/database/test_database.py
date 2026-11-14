"""Database testing (CRUD) of what Game saves, using the SQLite test double in tests/sqlite_db.py.
These check the data Game sends to the database. They should be re-run against Person B's
DatabaseManager once it exists."""
import pytest

from sqlite_db import SQLiteDatabase
from stubs import PlayerStub


@pytest.fixture
def sqlite_game(factory, tmp_path):
    def _make(codes, balance=1000, username="tester"):
        db = SQLiteDatabase(tmp_path / "test.db")
        player = PlayerStub(username=username, chipBalance=balance)
        game = factory.create_game(player, db, deck_type="stacked",
                                   deck_kwargs={"cards": factory.create_cards(codes)}, reshuffle_threshold=0)
        return game, player, db
    return _make


@pytest.mark.sunny
def test_create_records(sqlite_game):
    """DB-01 (Create): the first round creates the player's balance row and a hand row."""
    game, _, db = sqlite_game("10H 10C 9D 8S")
    assert db.getBalance("tester") is None
    game.startRound(100); game.playerAction("stand")
    assert db.getBalance("tester") == 1100
    assert len(db.getHands("tester")) == 1


@pytest.mark.sunny
def test_read_back_matches(sqlite_game):
    """DB-02 (Read): the stored hand has exactly the cards, actions, bet, outcome, and payout played."""
    game, _, db = sqlite_game("10H 10C 2D 7S 6C")
    game.startRound(100); game.playerAction("hit"); game.playerAction("stand")
    assert db.getHands("tester") == [("10H 2D 6C", "hit,stand", 100, "win", 100)]


@pytest.mark.sunny
def test_update_balance_single_row(sqlite_game):
    """DB-03 (Update): after several rounds there is still one balance row, holding the latest balance."""
    game, player, db = sqlite_game("10H 10C 9D 8S 10D 10S 7C 8H 10C QD 8D 8C")
    for _ in range(3):
        game.startRound(100); game.playerAction("stand")
    rows = db.conn.execute("SELECT COUNT(*) FROM players").fetchone()[0]
    assert rows == 1 and db.getBalance("tester") == player.getBalance() == 1000


@pytest.mark.sunny
def test_delete_history_only_that_player(factory, tmp_path):
    """DB-04 (Delete): deleting one player's history leaves other players' data untouched."""
    db = SQLiteDatabase(tmp_path / "multi.db")
    for name in ("alice", "bob"):
        player = PlayerStub(username=name)
        game = factory.create_game(player, db, deck_type="stacked",
                                   deck_kwargs={"cards": factory.create_cards("10H 10C 9D 8S")})
        game.startRound(50); game.playerAction("stand")
    db.deleteHistory("alice")
    assert db.getHands("alice") == [] and len(db.getHands("bob")) == 1
    assert db.getBalance("alice") == 1050


@pytest.mark.boundary
def test_split_and_double_stored_correctly(sqlite_game):
    """DB-05: a split stores two hand rows with their own bets; a doubled hand stores the doubled bet."""
    game, _, db = sqlite_game("8H 10C 8D 7S 3C 10D KH")
    game.startRound(100); game.playerAction("split"); game.playerAction("hit"); game.playerAction("stand")
    hands = db.getHands("tester")
    assert len(hands) == 2 and [h[2] for h in hands] == [100, 100]

    game, _, db2 = sqlite_game("5H 10C 6D 7S 10D 2C")
    db2.deleteHistory("tester")
    game.startRound(100); game.playerAction("double")
    assert db2.getHands("tester")[-1][2] == 200


@pytest.mark.rainy
def test_injection_style_username_stored_as_text(sqlite_game):
    """DB-06: a username containing SQL is stored as plain text (parameterized queries); no table is
    dropped. Shows the query style Person B's DatabaseManager should use."""
    evil = "x'); DROP TABLE hands; --"
    game, _, db = sqlite_game("10H 10C 9D 8S", username=evil)
    game.startRound(100); game.playerAction("stand")
    assert {"players", "hands"} <= db.tables()
    assert db.getBalance(evil) == 1100 and len(db.getHands(evil)) == 1


@pytest.mark.rainy
def test_negative_balance_refused_by_schema(sqlite_game):
    """DB-07: the balance column rejects negative values, so corrupt data can't be saved."""
    import sqlite3
    _, player, db = sqlite_game("10H 10C 9D 8S")
    player.chipBalance = -1
    with pytest.raises(sqlite3.IntegrityError):
        db.updateBalance(player)
