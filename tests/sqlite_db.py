"""SQLite test double for DatabaseManager.

Person B's DatabaseManager wasn't available in Sprint 2, so this stand-in writes to a real
SQLite file. It lets the database, crash-recovery (NFR5), and timing (NFR3) tests use real
disk writes instead of a list in memory. It follows the same interface as the stub:
    saveHand(player, hand, outcome, payout) -> bool
    updateBalance(player)
All queries are parameterized.
"""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS players (
    username TEXT PRIMARY KEY,
    balance  INTEGER NOT NULL CHECK (balance >= 0)
);
CREATE TABLE IF NOT EXISTS hands (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL,
    cards    TEXT NOT NULL,
    actions  TEXT NOT NULL,
    bet      INTEGER NOT NULL,
    outcome  TEXT NOT NULL,
    payout   INTEGER NOT NULL
);
"""


class SQLiteDatabase:
    def __init__(self, path=":memory:"):
        self.conn = sqlite3.connect(path)
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    # ----- interface used by Game -----
    def saveHand(self, player, hand, outcome, payout) -> bool:
        cards = " ".join(f"{c.rank}{c.suit}" for c in hand.cards)
        self.conn.execute(
            "INSERT INTO hands (username, cards, actions, bet, outcome, payout) VALUES (?, ?, ?, ?, ?, ?)",
            (player.username, cards, ",".join(hand.actions), hand.bet, outcome, payout))
        self.conn.commit()
        return True

    def updateBalance(self, player) -> None:
        self.conn.execute(
            "INSERT INTO players (username, balance) VALUES (?, ?) "
            "ON CONFLICT(username) DO UPDATE SET balance = excluded.balance",
            (player.username, player.getBalance()))
        self.conn.commit()

    # ----- helpers for tests -----
    def getBalance(self, username):
        row = self.conn.execute("SELECT balance FROM players WHERE username = ?", (username,)).fetchone()
        return row[0] if row else None

    def getHands(self, username):
        return self.conn.execute(
            "SELECT cards, actions, bet, outcome, payout FROM hands WHERE username = ? ORDER BY id",
            (username,)).fetchall()

    def deleteHistory(self, username) -> None:
        self.conn.execute("DELETE FROM hands WHERE username = ?", (username,))
        self.conn.commit()

    def tables(self):
        return {r[0] for r in self.conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}

    def close(self) -> None:
        self.conn.close()
