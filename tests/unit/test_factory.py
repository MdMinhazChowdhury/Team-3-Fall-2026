"""Unit tests: GameFactory."""
import pytest

from blackjack.dealer import Dealer
from blackjack.deck import Deck, StackedDeck
from blackjack.game import Game
from blackjack.hand import Hand
from stubs import DatabaseManagerStub, PlayerStub


@pytest.mark.sunny
def test_creates_each_object(factory):
    """UT-F01: factory returns the right class for each object."""
    assert isinstance(factory.create_deck(), Deck)
    assert isinstance(factory.create_hand(bet=10), Hand)
    assert isinstance(factory.create_dealer(), Dealer)
    assert isinstance(factory.create_game(PlayerStub(), DatabaseManagerStub()), Game)


@pytest.mark.sunny
def test_create_cards_from_codes(factory):
    """UT-F02: 'AH 10D KS' parses to the right ranks and suits."""
    cards = factory.create_cards("AH 10D KS 7c")
    assert [(c.rank, c.suit) for c in cards] == [(1, "H"), (10, "D"), (13, "S"), (7, "C")]


@pytest.mark.sunny
def test_register_new_deck_type(factory):
    """UT-F03: a new deck type can be added without changing Game (extensibility)."""
    class DoubleDeck(Deck):
        def reset(self):
            super().reset()
            self.cards = self.cards * 2

    factory.register_deck("double", DoubleDeck)
    assert factory.create_deck("double").cardsRemaining() == 104


@pytest.mark.sunny
def test_register_new_dealer_type(factory, make_hand):
    """UT-F04: a variant dealer (hits soft 17) plugs in through the factory."""
    class HitSoft17Dealer(Dealer):
        def shouldHit(self):
            v = self.hand.calculateValue()
            return v < 17 or (v == 17 and self.hand.isSoft())

    factory.register_dealer("h17", HitSoft17Dealer)
    dealer = factory.create_dealer("h17")
    dealer.hand = make_hand("AH 6D")
    assert dealer.shouldHit()


@pytest.mark.rainy
def test_unknown_types_rejected(factory):
    """UT-F05: unknown deck/dealer names raise ValueError."""
    with pytest.raises(ValueError):
        factory.create_deck("nope")
    with pytest.raises(ValueError):
        factory.create_dealer("nope")


@pytest.mark.rainy
def test_bad_card_code_rejected(factory):
    """UT-F06: malformed card codes raise an error."""
    with pytest.raises((ValueError, KeyError)):
        factory.create_cards("ZZ")


@pytest.mark.sunny
def test_stacked_deck_via_factory(factory):
    """UT-F07: factory builds a StackedDeck that keeps its order."""
    deck = factory.create_deck("stacked", cards=factory.create_cards("2H 3H"))
    assert isinstance(deck, StackedDeck)
    assert deck.draw().rank == 2
