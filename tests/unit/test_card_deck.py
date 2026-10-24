"""Unit tests: Card and Deck."""
import random
from collections import Counter

import pytest

from blackjack.card import Card
from blackjack.deck import Deck, StackedDeck


# ---------- Card ----------
@pytest.mark.sunny
@pytest.mark.parametrize("rank,expected", [(2, 2), (7, 7), (10, 10), (11, 10), (12, 10), (13, 10), (1, 11)])
def test_card_values(rank, expected):
    """UT-C01: number cards = face value, J/Q/K = 10, Ace = 11 (soft value)."""
    assert Card(rank, "H").getValue() == expected


@pytest.mark.sunny
def test_card_flip():
    """UT-C02: flip() toggles face up/down."""
    card = Card(5, "S")
    card.flip()
    assert card.faceUp is False
    card.flip()
    assert card.faceUp is True


@pytest.mark.rainy
@pytest.mark.parametrize("rank,suit", [(0, "H"), (14, "H"), (5, "X"), (-1, "S")])
def test_card_rejects_invalid(rank, suit):
    """UT-C03: invalid rank or suit raises ValueError."""
    with pytest.raises(ValueError):
        Card(rank, suit)


@pytest.mark.boundary
@pytest.mark.parametrize("rank", [1, 13])
def test_card_rank_bounds_accepted(rank):
    """UT-C04: lowest (Ace=1) and highest (King=13) ranks are valid."""
    assert Card(rank, "D").rank == rank


# ---------- Deck ----------
@pytest.mark.sunny
def test_deck_has_52_unique_cards():
    """UT-D01: new deck has 52 cards, no duplicates, 13 of each suit."""
    deck = Deck()
    assert deck.cardsRemaining() == 52
    assert len(set(deck.cards)) == 52
    assert Counter(c.suit for c in deck.cards) == {"H": 13, "D": 13, "C": 13, "S": 13}


@pytest.mark.sunny
def test_draw_removes_top_card():
    """UT-D02: draw() returns the top card face up and shrinks the deck."""
    deck = Deck()
    top = deck.cards[0]
    card = deck.draw()
    assert card == top and card.faceUp
    assert deck.cardsRemaining() == 51


@pytest.mark.sunny
def test_shuffle_keeps_same_cards():
    """UT-D03: shuffling changes order but not contents."""
    deck = Deck(rng=random.Random(42))
    before = list(deck.cards)
    deck.shuffle()
    assert deck.cards != before
    assert sorted(deck.cards, key=lambda c: (c.suit, c.rank)) == sorted(before, key=lambda c: (c.suit, c.rank))


@pytest.mark.sunny
def test_shuffle_is_unbiased():
    """UT-D04 (NFR6): over many shuffles each card lands in position 0 about equally often."""
    rng = random.Random(1234)
    counts = Counter()
    trials = 26_000
    for _ in range(trials):
        deck = Deck(rng=rng)
        deck.shuffle()
        counts[deck.cards[0]] += 1
    expected = trials / 52                     # 500
    assert len(counts) == 52
    assert all(abs(n - expected) < expected * 0.25 for n in counts.values())


@pytest.mark.boundary
def test_draw_last_card_then_empty_raises():
    """UT-D05: the 52nd draw works; the 53rd raises IndexError."""
    deck = Deck()
    for _ in range(52):
        deck.draw()
    assert deck.cardsRemaining() == 0
    with pytest.raises(IndexError):
        deck.draw()


@pytest.mark.sunny
def test_reset_restores_full_deck():
    """UT-D06: reset() after drawing restores 52 cards."""
    deck = Deck()
    for _ in range(10):
        deck.draw()
    deck.reset()
    assert deck.cardsRemaining() == 52


@pytest.mark.sunny
def test_stacked_deck_draw_order():
    """UT-D07: StackedDeck draws in the given order and ignores shuffle()."""
    cards = [Card(1, "H"), Card(13, "S"), Card(5, "D")]
    deck = StackedDeck(cards)
    deck.shuffle()
    assert [deck.draw() for _ in range(3)] == cards
