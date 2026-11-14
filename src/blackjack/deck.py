"""Deck classes (class diagram: Deck).

Deck        - standard 52-card deck, shuffled with Fisher-Yates (NFR6).
StackedDeck - deck with a fixed draw order, used for testing and demos.
"""
import random

from .card import Card, RANKS, SUITS


class Deck:
    def __init__(self, rng=None):
        # SystemRandom draws from the OS entropy source, so the shuffle is unbiased
        # and not predictable from a seed. Tests may pass a seeded random.Random.
        self._rng = rng if rng is not None else random.SystemRandom()
        self.cards = []
        self.reset()

    def reset(self) -> None:
        """Restore a full, ordered 52-card deck."""
        self.cards = [Card(rank, suit) for suit in SUITS for rank in RANKS]

    def shuffle(self) -> None:
        """Fisher-Yates shuffle: every permutation is equally likely (NFR6)."""
        for i in range(len(self.cards) - 1, 0, -1):
            j = self._rng.randrange(i + 1)          # 0 <= j <= i
            self.cards[i], self.cards[j] = self.cards[j], self.cards[i]

    def draw(self) -> Card:
        if not self.cards:
            raise IndexError("Cannot draw from an empty deck")
        card = self.cards.pop(0)
        card.faceUp = True
        return card

    def cardsRemaining(self) -> int:
        return len(self.cards)

    def removeCards(self, cards) -> None:
        """Take specific cards out of the deck (cards already on the table when reshuffling)."""
        for card in cards:
            if card in self.cards:
                self.cards.remove(card)


class StackedDeck(Deck):
    """Cards are drawn in exactly the order given. Never shuffles."""

    def __init__(self, cards):
        self._initial = [Card(c.rank, c.suit) for c in cards]
        super().__init__(rng=random.Random(0))

    def reset(self) -> None:
        self.cards = [Card(c.rank, c.suit) for c in self._initial]

    def shuffle(self) -> None:
        pass
