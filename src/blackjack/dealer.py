"""Dealer class (class diagram: Dealer)."""
from .hand import Hand

DEALER_STAND_VALUE = 17


class Dealer:
    def __init__(self, hand: Hand = None):
        self.hand = hand if hand is not None else Hand()

    def newHand(self, hand: Hand) -> None:
        self.hand = hand

    def revealHiddenCard(self) -> None:
        for card in self.hand.cards:
            if not card.faceUp:
                card.flip()

    def shouldHit(self) -> bool:
        """Fixed house rule (FR8): hit below 17, stand on any 17 or more."""
        return self.hand.calculateValue() < DEALER_STAND_VALUE

    def playTurn(self, deck) -> None:
        """Reveal the hole card, then hit until 17+ or bust.
        The dealer only draws from the top; it never looks at or reorders undealt cards (NFR6)."""
        self.revealHiddenCard()
        while self.shouldHit():
            self.hand.addCard(deck.draw())
