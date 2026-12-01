"""Unit tests: User, Player, Admin, Stats, password hashing (FR3, FR4, NFR4) - Phase 3."""
import pytest

from blackjack import Admin, DatabaseManager, Player, Stats, User, UserFactory
from blackjack.accounts import (ADMIN, GENERIC_LOGIN_ERROR, LOCKED_ERROR, MAX_FAILED_ATTEMPTS,
                                STARTING_BALANCE, hash_password, verify_password)


@pytest.fixture
def db():
    d = DatabaseManager(":memory:")
    yield d
    d.close()


@pytest.fixture
def admin(db):
    User.register(db, "boss", "adminpass1", role=ADMIN)
    user, _ = User.login(db, "boss", "adminpass1")
    return user


# ---------- hashing (NFR4) ----------
@pytest.mark.security
@pytest.mark.sunny
def test_AC01_password_stored_as_salted_hash():
    """AC-01: hash has algorithm, iterations, salt, digest; no plain text; same password -> different hashes."""
    h1, h2 = hash_password("blackjack1"), hash_password("blackjack1")
    assert h1.startswith("pbkdf2_sha256$") and "blackjack1" not in h1
    assert h1 != h2
    assert verify_password("blackjack1", h1) and verify_password("blackjack1", h2)


@pytest.mark.rainy
@pytest.mark.parametrize("stored", ["", "garbage", "md5$1$00$00", "pbkdf2_sha256$x$zz$00", None])
def test_AC02_bad_stored_hash_never_verifies(stored):
    """AC-02: corrupt or foreign hash strings fail closed instead of raising."""
    assert verify_password("anything1", stored) is False


@pytest.mark.security
@pytest.mark.sunny
def test_AC03_database_never_holds_plain_password(db):
    """AC-03: after register + login the password text appears nowhere in the users table."""
    User.register(db, "tyler", "Secret-Pass-99")
    User.login(db, "tyler", "Secret-Pass-99")
    rows = db.connection.execute("SELECT * FROM users").fetchall()
    assert all("Secret-Pass-99" not in str(tuple(r)) for r in rows)


# ---------- registration ----------
@pytest.mark.sunny
def test_AC04_register_creates_player_with_starting_balance(db):
    """AC-04: a new account is a Player with the 1,000-chip starting balance, unlocked."""
    user, error = User.register(db, "tyler", "blackjack1")
    assert error == "" and isinstance(user, Player)
    stored = db.getUser("tyler")
    assert stored.getBalance() == STARTING_BALANCE and not stored.isLocked


@pytest.mark.rainy
@pytest.mark.parametrize("username,password", [
    ("ab", "blackjack1"), ("x" * 21, "blackjack1"), ("bad name", "blackjack1"), ("rob';--", "blackjack1"),
    ("", "blackjack1"), ("tyler", "short"), ("tyler", ""), ("tyler", "p" * 129)])
def test_AC05_register_rejects_bad_input(db, username, password):
    """AC-05: usernames must be 3-20 letters/numbers/_ ; passwords 8-128 chars."""
    user, error = User.register(db, username, password)
    assert user is None and error
    assert db.listPlayers() == []


@pytest.mark.boundary
@pytest.mark.parametrize("username,password", [("abc", "12345678"), ("a" * 20, "p" * 128)])
def test_AC06_register_accepts_limits(db, username, password):
    """AC-06: exactly 3/20-char usernames and 8/128-char passwords are allowed."""
    assert User.register(db, username, password)[0] is not None


@pytest.mark.rainy
def test_AC07_duplicate_username_rejected_case_insensitive(db):
    """AC-07: 'Tyler' can't be registered once 'tyler' exists."""
    User.register(db, "tyler", "blackjack1")
    user, error = User.register(db, "Tyler", "different1")
    assert user is None and error == "That username is taken."


# ---------- login and lockout ----------
@pytest.mark.sunny
def test_AC08_login_success_loads_account(db):
    """AC-08: correct password returns the Player with balance, stats, and settings loaded."""
    User.register(db, "tyler", "blackjack1")
    user, error = User.login(db, "tyler", "blackjack1")
    assert error == "" and user.loggedIn and isinstance(user.stats, Stats)
    assert user.getBalance() == STARTING_BALANCE and user.settings["table_color"] == "Green"


@pytest.mark.rainy
def test_AC09_wrong_password_and_unknown_user_get_same_message(db):
    """AC-09: the error doesn't reveal whether the username exists."""
    User.register(db, "tyler", "blackjack1")
    assert User.login(db, "tyler", "wrongpass") == (None, GENERIC_LOGIN_ERROR)
    assert User.login(db, "nobody", "wrongpass") == (None, GENERIC_LOGIN_ERROR)
    assert db.getUser("tyler").failedAttempts == 1


@pytest.mark.boundary
def test_AC10_locks_on_fifth_failed_attempt(db):
    """AC-10: 4 failures leave the account open; the 5th locks it."""
    User.register(db, "tyler", "blackjack1")
    for _ in range(MAX_FAILED_ATTEMPTS - 1):
        assert User.login(db, "tyler", "nope-nope")[1] == GENERIC_LOGIN_ERROR
    assert not db.getUser("tyler").isLocked
    assert User.login(db, "tyler", "nope-nope")[1] == LOCKED_ERROR
    assert db.getUser("tyler").isLocked


@pytest.mark.security
@pytest.mark.rainy
def test_AC11_locked_account_rejects_correct_password(db):
    """AC-11: once locked, even the right password fails until an admin unlocks."""
    User.register(db, "tyler", "blackjack1")
    for _ in range(MAX_FAILED_ATTEMPTS):
        User.login(db, "tyler", "nope-nope")
    assert User.login(db, "tyler", "blackjack1") == (None, LOCKED_ERROR)


@pytest.mark.boundary
def test_AC12_success_resets_failed_count(db):
    """AC-12: 4 failures then a success -> count back to 0, so 4 more failures don't lock."""
    User.register(db, "tyler", "blackjack1")
    for _ in range(4):
        User.login(db, "tyler", "nope-nope")
    User.login(db, "tyler", "blackjack1")
    assert db.getUser("tyler").failedAttempts == 0
    for _ in range(4):
        User.login(db, "tyler", "nope-nope")
    assert not db.getUser("tyler").isLocked


@pytest.mark.rainy
@pytest.mark.parametrize("username,password", [(None, "x"), (123, "x"), ("tyler", None)])
def test_AC13_login_with_wrong_types_fails_cleanly(db, username, password):
    """AC-13: non-string input fails without raising."""
    User.register(db, "tyler", "blackjack1")
    assert User.login(db, username, password)[0] is None


# ---------- Player ----------
@pytest.mark.rainy
@pytest.mark.parametrize("amount", [0, -5, 1001, 2.5, True, "10", None])
def test_AC14_player_placeBet_rejects_bad_amounts(amount):
    """AC-14: placeBet only takes positive whole numbers within the balance."""
    p = Player("tyler", hash_password("x" * 8), chipBalance=1000)
    assert p.placeBet(amount) is False and p.getBalance() == 1000


@pytest.mark.boundary
def test_AC15_player_can_bet_entire_balance_but_not_go_negative():
    """AC-15: all-in works; adjustBalance can't push the balance below 0."""
    p = Player("tyler", "h", chipBalance=100)
    assert p.placeBet(100) and p.getBalance() == 0
    with pytest.raises(ValueError):
        p.adjustBalance(-1)


# ---------- Stats ----------
@pytest.mark.sunny
def test_AC16_stats_update_and_win_rate():
    """AC-16: blackjacks count as wins, busts as losses; win rate = wins / hands."""
    s = Stats()
    for outcome, payout in [("win", 10), ("blackjack", 15), ("bust", -10), ("loss", -10), ("push", 0)]:
        s.update(outcome, payout)
    assert (s.handsPlayed, s.wins, s.losses, s.pushes, s.blackjacks, s.busts, s.netChips) == (5, 2, 2, 1, 1, 1, 5)
    assert s.getWinRate() == pytest.approx(0.4)


@pytest.mark.boundary
def test_AC17_win_rate_with_no_hands_is_zero():
    """AC-17: no division by zero before the first hand."""
    assert Stats().getWinRate() == 0.0


# ---------- Admin ----------
@pytest.mark.sunny
def test_AC18_admin_unlocks_account_and_logs_it(db, admin):
    """AC-18: unlock resets failed attempts and status; the log has the admin and a timestamp."""
    User.register(db, "tyler", "blackjack1")
    for _ in range(MAX_FAILED_ATTEMPTS):
        User.login(db, "tyler", "nope-nope")
    player = admin.searchPlayer("tyler")
    admin.unlockAccount(player)
    assert not db.getUser("tyler").isLocked and db.getUser("tyler").failedAttempts == 0
    assert User.login(db, "tyler", "blackjack1")[0] is not None
    log = db.getAdminLog()
    assert log[0]["admin"] == "boss" and log[0]["action"] == "unlock" and log[0]["at"]


@pytest.mark.sunny
def test_AC19_admin_resets_balance_and_logs_old_and_new(db, admin):
    """AC-19: balance change is saved and logged as 'old -> new'."""
    User.register(db, "tyler", "blackjack1")
    player = admin.searchPlayer("tyler")
    assert admin.resetBalance(player, "2500")
    assert db.getUser("tyler").getBalance() == 2500
    assert db.getAdminLog()[0]["details"] == "1000 -> 2500"


@pytest.mark.rainy
@pytest.mark.parametrize("amount", ["-1", "abc", "", "1e3", "10.5", 10.5, True, None, -50])
def test_AC20_admin_rejects_invalid_balance(db, admin, amount):
    """AC-20: negative or non-numeric balances are rejected and nothing is logged."""
    User.register(db, "tyler", "blackjack1")
    player = admin.searchPlayer("tyler")
    assert admin.resetBalance(player, amount) is False
    assert db.getUser("tyler").getBalance() == 1000 and db.getAdminLog() == []


@pytest.mark.boundary
def test_AC21_admin_can_set_balance_to_zero(db, admin):
    """AC-21: a balance of exactly 0 is allowed."""
    User.register(db, "tyler", "blackjack1")
    assert admin.resetBalance(admin.searchPlayer("tyler"), 0)
    assert db.getUser("tyler").getBalance() == 0


@pytest.mark.rainy
def test_AC22_search_unknown_player_or_admin_returns_none(db, admin):
    """AC-22: 'Player not found' for missing users; admins aren't returned as players."""
    assert admin.searchPlayer("ghost") is None
    assert admin.searchPlayer("boss") is None


@pytest.mark.security
@pytest.mark.rainy
def test_AC23_admin_actions_require_login(db):
    """AC-23: an Admin object that hasn't logged in can't change anything."""
    User.register(db, "boss", "adminpass1", role=ADMIN)
    not_logged_in = db.getUser("boss")
    with pytest.raises(PermissionError):
        not_logged_in.searchPlayer("tyler")


# ---------- UserFactory ----------
@pytest.mark.sunny
def test_AC24_user_factory_builds_role_classes_and_accepts_new_roles(db):
    """AC-24: stored role -> class; a new role is added by registering a class."""
    assert isinstance(UserFactory.create("player", username="a", passwordHash="h"), Player)
    assert isinstance(UserFactory.create("admin", username="b", passwordHash="h", chipBalance=5), Admin)

    class Guest(Player):
        role = "guest"
    UserFactory.register("guest", Guest)
    try:
        assert isinstance(UserFactory.create("guest", username="g", passwordHash="h"), Guest)
    finally:
        UserFactory._roles.pop("guest")
    with pytest.raises(ValueError):
        UserFactory.create("superuser", username="x", passwordHash="h")
