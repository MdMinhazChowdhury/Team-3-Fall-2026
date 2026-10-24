"""Factory for game objects.

Everything that creates Cards, Decks, Hands, Dealers, or Games goes through here, so a
new variant (e.g. a 6-deck shoe, a dealer that hits soft 17) is added by registering a
class instead of editing Game or the GUI.

    factory = GameFactory()
    factory.register_deck("six_deck", SixDeckShoe)
    game = factory.create_game(player, db, deck_type="six_deck")
"""
from .card import Card
from .deck import Deck, StackedDeck
from .dealer import Dealer
from .hand import Hand

_RANK_CODES = {"A": 1, "J": 11, "Q": 12, "K": 13}


class GameFactory:
    def __init__(self):
        self._decks = {"standard": Deck, "stacked": StackedDeck}
        self._dealers = {"standard": Dealer}
        self._hand_cls = Hand
        self._card_cls = Card

    # ---------- registration (extension points) ----------
    def register_deck(self, name: str, cls) -> None:
        self._decks[name] = cls

    def register_dealer(self, name: str, cls) -> None:
        self._dealers[name] = cls

    def set_hand_class(self, cls) -> None:
        self._hand_cls = cls

    # ---------- creation ----------
    def create_card(self, rank: int, suit: str, faceUp: bool = True) -> Card:
        return self._card_cls(rank, suit, faceUp)

    def create_cards(self, codes: str) -> list:
        """'AH KS 10D 7C' -> [Card(1,'H'), Card(13,'S'), Card(10,'D'), Card(7,'C')]."""
        cards = []
        for code in codes.split():
            rank_part, suit = code[:-1].upper(), code[-1].upper()
            rank = _RANK_CODES[rank_part] if rank_part in _RANK_CODES else int(rank_part)
            cards.append(self.create_card(rank, suit))
        return cards

    def create_deck(self, deck_type: str = "standard", shuffle: bool = True, **kwargs):
        if deck_type not in self._decks:
            raise ValueError(f"Unknown deck type: {deck_type}")
        deck = self._decks[deck_type](**kwargs)
        if shuffle:
            deck.shuffle()
        return deck

    def create_hand(self, bet: int = 0, isSplitHand: bool = False) -> Hand:
        return self._hand_cls(bet=bet, isSplitHand=isSplitHand)

    def create_dealer(self, dealer_type: str = "standard") -> Dealer:
        if dealer_type not in self._dealers:
            raise ValueError(f"Unknown dealer type: {dealer_type}")
        return self._dealers[dealer_type](self.create_hand())

    def create_game(self, player, db, deck_type: str = "standard", dealer_type: str = "standard",
                    deck_kwargs: dict = None, **game_kwargs):
        from .game import Game
        deck = self.create_deck(deck_type, **(deck_kwargs or {}))
        dealer = self.create_dealer(dealer_type)
        return Game(player, dealer, deck, db, factory=self, **game_kwargs)
