"""Test stubs for classes owned by other team members (Player, Stats, DatabaseManager).

They follow the Phase 1.2 class diagram signatures so the real classes can be swapped
in without changing the game logic. Each stub records calls so tests can assert on them.
"""


class StatsStub:
    def __init__(self):
        self.updates = []           # (outcome, payout)

    def update(self, outcome: str, payout: int) -> None:
        self.updates.append((outcome, payout))


class PlayerStub:
    def __init__(self, username: str = "tester", chipBalance: int = 1000):
        self.username = username
        self.chipBalance = chipBalance
        self.hands = []
        self.stats = StatsStub()

    def getBalance(self) -> int:
        return self.chipBalance

    def placeBet(self, amount: int) -> bool:
        if amount <= 0 or amount > self.chipBalance:
            return False
        self.chipBalance -= amount
        return True

    def adjustBalance(self, amount: int) -> None:
        self.chipBalance += amount


class DatabaseManagerStub:
    def __init__(self):
        self.saved_hands = []       # dicts with player, cards, actions, bet, outcome, payout
        self.balance_saves = []     # balance at each updateBalance() call

    def saveHand(self, player, hand, outcome: str, payout: int) -> bool:
        self.saved_hands.append({
            "player": player.username,
            "cards": list(hand.cards),
            "actions": list(hand.actions),
            "bet": hand.bet,
            "outcome": outcome,
            "payout": payout,
        })
        return True

    def updateBalance(self, player) -> None:
        self.balance_saves.append(player.getBalance())
