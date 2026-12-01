"""Account classes (class diagram: User, Player, Admin, Stats).

Passwords are stored only as salted PBKDF2-SHA256 hashes (NFR4) and are never logged or
put in error messages. After MAX_FAILED_ATTEMPTS wrong passwords in a row the account is
locked until an admin unlocks it.

User objects are created by UserFactory (from the role stored in the database), so a new
role is added by registering a class instead of editing the login code.
"""
import hashlib
import hmac
import re
import secrets

PBKDF2_ITERATIONS = 200_000
MAX_FAILED_ATTEMPTS = 5
STARTING_BALANCE = 1000
MIN_PASSWORD_LENGTH = 8
USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_]{3,20}$")

PLAYER = "player"
ADMIN = "admin"

DEFAULT_SETTINGS = {"card_back": "Blue", "table_color": "Green"}

GENERIC_LOGIN_ERROR = "Invalid username or password."
LOCKED_ERROR = "Account locked after 5 failed attempts. Contact an admin to unlock it."

# A real hash of a random password, checked when the username doesn't exist so a
# missing account takes as long as a wrong password (no username probing by timing).
_DUMMY_HASH = None


# ---------- password hashing (NFR4) ----------
def hash_password(password: str, salt: bytes = None, iterations: int = PBKDF2_ITERATIONS) -> str:
    """Returns 'pbkdf2_sha256$<iterations>$<salt hex>$<hash hex>'."""
    salt = salt if salt is not None else secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"pbkdf2_sha256${iterations}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algorithm, iterations, salt_hex, hash_hex = stored.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"),
                                     bytes.fromhex(salt_hex), int(iterations))
    except (ValueError, AttributeError):
        return False
    return hmac.compare_digest(digest.hex(), hash_hex)


def validate_username(username: str) -> str:
    """Returns an error message, or '' if the username is allowed."""
    if not isinstance(username, str) or not USERNAME_PATTERN.match(username):
        return "Username must be 3-20 letters, numbers, or underscores."
    return ""


def validate_password(password: str) -> str:
    if not isinstance(password, str) or len(password) < MIN_PASSWORD_LENGTH:
        return f"Password must be at least {MIN_PASSWORD_LENGTH} characters."
    if len(password) > 128:
        return "Password must be 128 characters or fewer."
    return ""


# ---------- Stats ----------
class Stats:
    def __init__(self, handsPlayed=0, wins=0, losses=0, pushes=0, blackjacks=0, busts=0, netChips=0):
        self.handsPlayed = handsPlayed
        self.wins = wins              # includes blackjacks
        self.losses = losses          # includes busts
        self.pushes = pushes
        self.blackjacks = blackjacks
        self.busts = busts
        self.netChips = netChips

    def update(self, outcome: str, payout: int) -> None:
        self.handsPlayed += 1
        self.netChips += payout
        if outcome in ("win", "blackjack"):
            self.wins += 1
            if outcome == "blackjack":
                self.blackjacks += 1
        elif outcome in ("loss", "bust"):
            self.losses += 1
            if outcome == "bust":
                self.busts += 1
        elif outcome == "push":
            self.pushes += 1

    def getWinRate(self) -> float:
        """Wins / hands played, 0.0 when no hands have been played."""
        return self.wins / self.handsPlayed if self.handsPlayed else 0.0


# ---------- users ----------
class User:
    role = None

    def __init__(self, username, passwordHash, failedAttempts=0, isLocked=False, db=None):
        self.username = username
        self.passwordHash = passwordHash
        self.failedAttempts = failedAttempts
        self.isLocked = isLocked
        self.db = db
        self.loggedIn = False

    @property
    def isAdmin(self) -> bool:
        return self.role == ADMIN

    @staticmethod
    def register(db, username: str, password: str, role: str = PLAYER):
        """Creates a new account. Returns (user, '') or (None, error message)."""
        error = validate_username(username) or validate_password(password)
        if error:
            return None, error
        if db.getUser(username) is not None:
            return None, "That username is taken."
        user = UserFactory.create(role, username=username, passwordHash=hash_password(password), db=db)
        if not db.createUser(user):
            return None, "That username is taken."
        return user, ""

    @staticmethod
    def login(db, username: str, password: str):
        """Login sequence (Phase 1.2): getUser -> verify hash -> saveUser.
        Returns (user, '') or (None, error message). Account data is only returned after a
        successful login (NFR4)."""
        global _DUMMY_HASH
        user = db.getUser(username) if isinstance(username, str) else None
        if user is None:
            if _DUMMY_HASH is None:
                _DUMMY_HASH = hash_password(secrets.token_hex(8))
            verify_password(password or "", _DUMMY_HASH)
            return None, GENERIC_LOGIN_ERROR
        if user.isLocked:
            return None, LOCKED_ERROR
        if not verify_password(password or "", user.passwordHash):
            user.failedAttempts += 1
            if user.failedAttempts >= MAX_FAILED_ATTEMPTS:
                user.isLocked = True
            db.saveUser(user)
            return None, LOCKED_ERROR if user.isLocked else GENERIC_LOGIN_ERROR
        user.failedAttempts = 0
        db.saveUser(user)
        if isinstance(user, Player):
            user.stats = db.getStats(user)
        user.loggedIn = True
        return user, ""

    def logout(self) -> None:
        self.loggedIn = False


class Player(User):
    role = PLAYER

    def __init__(self, username, passwordHash, failedAttempts=0, isLocked=False, db=None,
                 chipBalance=STARTING_BALANCE, settings=None, stats=None):
        super().__init__(username, passwordHash, failedAttempts, isLocked, db)
        self.chipBalance = chipBalance
        self.hands = []
        self.stats = stats if stats is not None else Stats()
        self.settings = dict(DEFAULT_SETTINGS, **(settings or {}))

    def getBalance(self) -> int:
        return self.chipBalance

    def placeBet(self, amount: int) -> bool:
        if isinstance(amount, bool) or not isinstance(amount, int) or amount <= 0 or amount > self.chipBalance:
            return False
        self.chipBalance -= amount
        return True

    def adjustBalance(self, amount: int) -> None:
        if self.chipBalance + amount < 0:
            raise ValueError("Balance can't go below 0.")
        self.chipBalance += amount


class Admin(User):
    role = ADMIN

    def _require_login(self):
        if not self.loggedIn:
            raise PermissionError("Admin must be logged in.")

    def searchPlayer(self, username: str):
        """Returns the Player, or None if there is no player with that username."""
        self._require_login()
        user = self.db.getUser(username)
        return user if isinstance(user, Player) else None

    def unlockAccount(self, player) -> None:
        self._require_login()
        player.isLocked = False
        player.failedAttempts = 0
        self.db.saveUser(player)
        self.db.logAdminAction(self.username, player.username, "unlock", "Account unlocked")

    def resetBalance(self, player, amount) -> bool:
        """Sets the balance. Rejects negative or non-numeric values."""
        self._require_login()
        try:
            if isinstance(amount, bool) or isinstance(amount, float):
                raise ValueError
            amount = int(str(amount).strip())
        except (TypeError, ValueError):
            return False
        if amount < 0 or amount > 10 ** 12:
            return False
        old = player.chipBalance
        player.chipBalance = amount
        self.db.saveUser(player)
        self.db.logAdminAction(self.username, player.username, "reset_balance", f"{old} -> {amount}")
        return True


# ---------- factory ----------
class UserFactory:
    """Creates the right User subclass for a stored role. New roles: UserFactory.register()."""
    _roles = {PLAYER: Player, ADMIN: Admin}

    @classmethod
    def register(cls, role: str, user_cls) -> None:
        cls._roles[role] = user_cls

    @classmethod
    def create(cls, role: str, **fields):
        if role not in cls._roles:
            raise ValueError(f"Unknown role: {role}")
        user_cls = cls._roles[role]
        if not issubclass(user_cls, Player):
            for key in ("chipBalance", "settings", "stats"):
                fields.pop(key, None)
        return user_cls(**fields)
