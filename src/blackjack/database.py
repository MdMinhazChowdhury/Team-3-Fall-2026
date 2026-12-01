"""DatabaseManager (class diagram: DatabaseManager) - all SQLite access.

Every query is parameterized. A finished hand and the new balance are written in one
transaction, so history and balance can't disagree (NFR5). Uses only the standard library.
"""
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from .accounts import ADMIN, PLAYER, Player, Stats, UserFactory

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    username        TEXT PRIMARY KEY COLLATE NOCASE,
    password_hash   TEXT NOT NULL,
    role            TEXT NOT NULL CHECK (role IN ('player', 'admin')),
    failed_attempts INTEGER NOT NULL DEFAULT 0,
    is_locked       INTEGER NOT NULL DEFAULT 0,
    balance         INTEGER NOT NULL DEFAULT 0 CHECK (balance >= 0),
    card_back       TEXT NOT NULL DEFAULT 'Blue',
    table_color     TEXT NOT NULL DEFAULT 'Green',
    created_at      TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS hands (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL REFERENCES users(username) ON DELETE CASCADE,
    played_at     TEXT NOT NULL,
    bet           INTEGER NOT NULL CHECK (bet > 0),
    player_cards  TEXT NOT NULL,
    dealer_cards  TEXT NOT NULL,
    actions       TEXT NOT NULL,
    outcome       TEXT NOT NULL CHECK (outcome IN ('win', 'blackjack', 'push', 'loss', 'bust')),
    payout        INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_hands_user ON hands(username, id);
CREATE TABLE IF NOT EXISTS admin_log (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    admin     TEXT NOT NULL,
    target    TEXT NOT NULL,
    action    TEXT NOT NULL,
    details   TEXT NOT NULL,
    at        TEXT NOT NULL
);
"""

_RANK_NAMES = {1: "A", 11: "J", 12: "Q", 13: "K"}


def default_db_path() -> Path:
    return Path.home() / ".blackjack_simulator" / "blackjack.db"


def card_code(card) -> str:
    return f"{_RANK_NAMES.get(card.rank, str(card.rank))}{card.suit}"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class DatabaseManager:
    def __init__(self, path=None):
        if path is None:
            path = default_db_path()
        if str(path) != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.path = str(path)
        self.connection = sqlite3.connect(self.path)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.connection.executescript(SCHEMA)
        self.connection.commit()

    # ---------- users ----------
    def getUser(self, username):
        if not isinstance(username, str):
            return None
        row = self.connection.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        if row is None:
            return None
        fields = dict(username=row["username"], passwordHash=row["password_hash"],
                      failedAttempts=row["failed_attempts"], isLocked=bool(row["is_locked"]), db=self)
        if row["role"] == PLAYER:
            fields.update(chipBalance=row["balance"],
                          settings={"card_back": row["card_back"], "table_color": row["table_color"]})
        return UserFactory.create(row["role"], **fields)

    def createUser(self, user) -> bool:
        """Inserts a new account. False if the username already exists."""
        balance = user.chipBalance if isinstance(user, Player) else 0
        settings = getattr(user, "settings", {"card_back": "Blue", "table_color": "Green"})
        try:
            with self.connection:
                self.connection.execute(
                    "INSERT INTO users (username, password_hash, role, failed_attempts, is_locked, balance,"
                    " card_back, table_color, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (user.username, user.passwordHash, user.role, user.failedAttempts, int(user.isLocked),
                     balance, settings["card_back"], settings["table_color"], _now()))
        except sqlite3.IntegrityError:
            return False
        return True

    def saveUser(self, user) -> None:
        """Updates an existing account (password hash, lockout state, balance, settings)."""
        params = [user.passwordHash, user.failedAttempts, int(user.isLocked)]
        sql = "UPDATE users SET password_hash = ?, failed_attempts = ?, is_locked = ?"
        if isinstance(user, Player):
            sql += ", balance = ?, card_back = ?, table_color = ?"
            params += [user.chipBalance, user.settings["card_back"], user.settings["table_color"]]
        with self.connection:
            self.connection.execute(sql + " WHERE username = ?", params + [user.username])

    def listPlayers(self) -> list:
        rows = self.connection.execute(
            "SELECT username, balance, is_locked, failed_attempts FROM users WHERE role = ? ORDER BY username",
            (PLAYER,)).fetchall()
        return [dict(r) for r in rows]

    # ---------- interface used by Game ----------
    def saveHand(self, player, hand, outcome: str, payout: int) -> bool:
        """Saves one finished hand and the player's balance in a single transaction."""
        dealer_cards = getattr(hand, "dealerCards", [])
        with self.connection:
            self.connection.execute(
                "INSERT INTO hands (username, played_at, bet, player_cards, dealer_cards, actions, outcome, payout)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (player.username, _now(), hand.bet, " ".join(card_code(c) for c in hand.cards),
                 " ".join(card_code(c) for c in dealer_cards), ",".join(hand.actions), outcome, payout))
            self.connection.execute("UPDATE users SET balance = ? WHERE username = ?",
                                    (player.getBalance(), player.username))
        return True

    def updateBalance(self, player) -> None:
        with self.connection:
            self.connection.execute("UPDATE users SET balance = ? WHERE username = ?",
                                    (player.getBalance(), player.username))

    # ---------- history and stats (FR10) ----------
    def getHandHistory(self, player, limit: int = None) -> list:
        """Newest first. Each item is a dict with the columns of the hands table."""
        sql = ("SELECT id, played_at, bet, player_cards, dealer_cards, actions, outcome, payout"
               " FROM hands WHERE username = ? ORDER BY id DESC")
        params = [player.username]
        if limit is not None:
            sql += " LIMIT ?"
            params.append(int(limit))
        return [dict(r) for r in self.connection.execute(sql, params).fetchall()]

    def getStats(self, player) -> Stats:
        row = self.connection.execute(
            """SELECT COUNT(*) AS played,
                      COALESCE(SUM(outcome IN ('win', 'blackjack')), 0) AS wins,
                      COALESCE(SUM(outcome IN ('loss', 'bust')), 0) AS losses,
                      COALESCE(SUM(outcome = 'push'), 0) AS pushes,
                      COALESCE(SUM(outcome = 'blackjack'), 0) AS blackjacks,
                      COALESCE(SUM(outcome = 'bust'), 0) AS busts,
                      COALESCE(SUM(payout), 0) AS net
               FROM hands WHERE username = ?""", (player.username,)).fetchone()
        return Stats(row["played"], row["wins"], row["losses"], row["pushes"],
                     row["blackjacks"], row["busts"], row["net"])

    def getExtraStats(self, player) -> dict:
        """Secondary stats for the stats screen."""
        row = self.connection.execute(
            """SELECT COALESCE(AVG(bet), 0) AS avg_bet,
                      COALESCE(MAX(payout), 0) AS biggest_win,
                      COALESCE(MIN(payout), 0) AS biggest_loss,
                      COALESCE(SUM(actions LIKE '%double%'), 0) AS doubles,
                      COALESCE(SUM(actions LIKE '%double%' AND outcome IN ('win', 'blackjack')), 0) AS double_wins,
                      COALESCE(SUM(actions LIKE '%split%'), 0) AS splits
               FROM hands WHERE username = ?""", (player.username,)).fetchone()
        return dict(row)

    # ---------- admin log ----------
    def logAdminAction(self, admin: str, target: str, action: str, details: str) -> None:
        with self.connection:
            self.connection.execute(
                "INSERT INTO admin_log (admin, target, action, details, at) VALUES (?, ?, ?, ?, ?)",
                (admin, target, action, details, _now()))

    def getAdminLog(self, limit: int = 50) -> list:
        rows = self.connection.execute(
            "SELECT at, admin, target, action, details FROM admin_log ORDER BY id DESC LIMIT ?",
            (int(limit),)).fetchall()
        return [dict(r) for r in rows]

    def close(self) -> None:
        self.connection.close()


__all__ = ["DatabaseManager", "default_db_path", "card_code", "ADMIN", "PLAYER"]
