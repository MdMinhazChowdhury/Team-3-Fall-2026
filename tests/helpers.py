"""Shared helpers for the Sprint 2 tests."""
import time

from blackjack.game import PLAYER_TURN


class NullStats:
    def update(self, outcome, payout):
        pass


class LeanPlayer:
    """Player that keeps no history, for long stability runs."""
    def __init__(self, balance=10**12, username="lean"):
        self.username = username
        self.chipBalance = balance
        self.stats = NullStats()

    def getBalance(self):
        return self.chipBalance

    def placeBet(self, amount):
        if 0 < amount <= self.chipBalance:
            self.chipBalance -= amount
            return True
        return False

    def adjustBalance(self, amount):
        self.chipBalance += amount


class NullDB:
    def saveHand(self, player, hand, outcome, payout):
        return True

    def updateBalance(self, player):
        pass


def play_random_round(game, rng, bets=(10, 25, 50, 100), timings=None):
    """Bet, then pick random legal actions until the round ends.
    If `timings` is a list, the duration of every call is appended to it."""
    def timed(fn, *args):
        start = time.perf_counter()
        result = fn(*args)
        if timings is not None:
            timings.append(time.perf_counter() - start)
        return result

    assert timed(game.startRound, rng.choice(bets)), game.lastError
    while game.state == PLAYER_TURN:
        assert timed(game.playerAction, rng.choice(game.availableActions())), game.lastError


def cards_on_table(game):
    return [c for h in game.hands for c in h.cards] + list(game.dealer.hand.cards)


def percentile(values, pct):
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(len(ordered) * pct / 100))]
