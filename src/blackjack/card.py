"""Card class (class diagram: Card)."""

SUITS = ("H", "D", "C", "S")          # hearts, diamonds, clubs, spades
RANKS = tuple(range(1, 14))           # 1 = Ace, 11 = Jack, 12 = Queen, 13 = King

_RANK_NAMES = {1: "A", 11: "J", 12: "Q", 13: "K"}


class Card:
    def __init__(self, rank: int, suit: str, faceUp: bool = True):
        if rank not in RANKS:
            raise ValueError(f"Invalid rank: {rank}")
        if suit not in SUITS:
            raise ValueError(f"Invalid suit: {suit}")
        self.rank = rank
        self.suit = suit
        self.faceUp = faceUp

    def getValue(self) -> int:
        """Blackjack value. Aces return 11; Hand.calculateValue() drops them to 1 when needed."""
        if self.rank == 1:
            return 11
        return min(self.rank, 10)

    def isAce(self) -> bool:
        return self.rank == 1

    def flip(self) -> None:
        self.faceUp = not self.faceUp

    def __repr__(self) -> str:
        label = f"{_RANK_NAMES.get(self.rank, str(self.rank))}{self.suit}"
        return label if self.faceUp else f"[{label}]"

    def __eq__(self, other) -> bool:
        return isinstance(other, Card) and (self.rank, self.suit) == (other.rank, other.suit)

    def __hash__(self) -> int:
        return hash((self.rank, self.suit))
