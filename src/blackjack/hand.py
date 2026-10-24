"""Hand class (class diagram: Hand)."""
from .card import Card


class Hand:
    def __init__(self, bet: int = 0, isSplitHand: bool = False):
        self.cards = []
        self.bet = bet
        self.isDoubled = False
        self.isSplitHand = isSplitHand   # split hands can't be a natural blackjack
        self.isStood = False             # True once the hand is finished (stand/double/bust/21)
        self.actions = []                # actions taken, saved with the hand history (FR10)

    def addCard(self, card: Card) -> None:
        self.cards.append(card)

    def calculateValue(self, include_hidden: bool = True) -> int:
        """Best total <= 21 if possible. Aces count 11, dropping to 1 one at a time."""
        cards = self.cards if include_hidden else [c for c in self.cards if c.faceUp]
        total = sum(c.getValue() for c in cards)
        aces = sum(1 for c in cards if c.isAce())
        while total > 21 and aces:
            total -= 10
            aces -= 1
        return total

    def visibleValue(self) -> int:
        """Total of face-up cards only (what the GUI shows for the dealer)."""
        return self.calculateValue(include_hidden=False)

    def isSoft(self) -> bool:
        """True if an ace is currently being counted as 11."""
        hard_total = sum(1 if c.isAce() else c.getValue() for c in self.cards)
        return any(c.isAce() for c in self.cards) and hard_total + 10 <= 21

    def isBlackjack(self) -> bool:
        return len(self.cards) == 2 and self.calculateValue() == 21 and not self.isSplitHand

    def isBust(self) -> bool:
        return self.calculateValue() > 21

    def canSplit(self) -> bool:
        """Only an unplayed pair of the same rank can be split."""
        return (len(self.cards) == 2
                and self.cards[0].rank == self.cards[1].rank
                and not self.isSplitHand
                and not self.isStood)

    def canDouble(self) -> bool:
        """Only allowed on the first two cards (no doubling after hitting)."""
        return len(self.cards) == 2 and not self.isDoubled and not self.isStood

    def __repr__(self) -> str:
        return f"Hand({self.cards}, value={self.calculateValue()}, bet={self.bet})"
