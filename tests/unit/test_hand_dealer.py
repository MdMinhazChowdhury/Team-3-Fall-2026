"""Unit tests: Hand and Dealer."""
import pytest

from blackjack.dealer import Dealer
from blackjack.deck import StackedDeck


# ---------- Hand scoring ----------
@pytest.mark.sunny
@pytest.mark.parametrize("codes,value", [
    ("10H 7D", 17),
    ("5H 6D 9C", 20),
    ("KH QD", 20),
    ("AH 7D", 18),          # soft 18
    ("AH 7D 9C", 17),       # ace drops to 1
    ("AH AD", 12),          # one ace 11, one ace 1
    ("AH AD 9C", 21),
    ("AH AD AC AS", 14),
])
def test_hand_value(make_hand, codes, value):
    """UT-H01: totals, including soft/hard aces (FR13)."""
    assert make_hand(codes).calculateValue() == value


@pytest.mark.sunny
def test_soft_and_hard(make_hand):
    """UT-H02: isSoft() is True only while an ace counts as 11."""
    assert make_hand("AH 6D").isSoft()
    assert not make_hand("AH 6D 9C").isSoft()
    assert not make_hand("10H 6D").isSoft()


@pytest.mark.sunny
@pytest.mark.parametrize("codes", ["AH KD", "10S AC", "AD JD"])
def test_blackjack(make_hand, codes):
    """UT-H03: Ace + 10-value card on two cards is blackjack."""
    assert make_hand(codes).isBlackjack()


@pytest.mark.boundary
def test_three_card_21_is_not_blackjack(make_hand):
    """UT-H04: 21 with three cards is not blackjack."""
    hand = make_hand("7H 7D 7C")
    assert hand.calculateValue() == 21 and not hand.isBlackjack()


@pytest.mark.boundary
def test_split_hand_21_is_not_blackjack(make_hand):
    """UT-H05: A+K on a split hand is 21, not a natural."""
    assert not make_hand("AH KD", isSplitHand=True).isBlackjack()


@pytest.mark.boundary
def test_bust_boundary(make_hand):
    """UT-H06: 21 is not bust, 22 is."""
    assert not make_hand("10H 5D 6C").isBust()
    assert make_hand("10H 5D 7C").isBust()


@pytest.mark.sunny
def test_hidden_card_excluded_from_visible_value(make_hand):
    """UT-H07: visibleValue() ignores face-down cards."""
    hand = make_hand("10H 9D")
    hand.cards[1].faceUp = False
    assert hand.visibleValue() == 10
    assert hand.calculateValue() == 19


# ---------- Split / double rules ----------
@pytest.mark.sunny
@pytest.mark.parametrize("codes", ["8H 8D", "AH AS", "KH KC"])
def test_can_split_pairs(make_hand, codes):
    """UT-H08: same-rank pairs can be split."""
    assert make_hand(codes).canSplit()


@pytest.mark.rainy
@pytest.mark.parametrize("codes", ["8H 9D", "KH QD", "10H JD", "8H 8D 2C"])
def test_cannot_split_non_pairs(make_hand, codes):
    """UT-H09: non-pairs (including mixed 10-value cards) and 3-card hands can't split."""
    assert not make_hand(codes).canSplit()


@pytest.mark.sunny
def test_can_double_on_two_cards(make_hand):
    """UT-H10: double allowed on the first two cards."""
    assert make_hand("5H 6D").canDouble()


@pytest.mark.rainy
def test_cannot_double_after_hit_or_twice(make_hand):
    """UT-H11: no double after hitting, after doubling, or after standing."""
    assert not make_hand("5H 6D 2C").canDouble()
    doubled = make_hand("5H 6D")
    doubled.isDoubled = True
    assert not doubled.canDouble()
    stood = make_hand("5H 6D")
    stood.isStood = True
    assert not stood.canDouble()


# ---------- Dealer ----------
def _dealer_with(make_hand, codes, hole_down=True):
    hand = make_hand(codes)
    if hole_down:
        hand.cards[1].faceUp = False
    return Dealer(hand)


@pytest.mark.sunny
def test_dealer_hits_until_17(make_hand, factory):
    """UT-DL01: dealer with 12 hits 3 then 2 and stands on 17 (FR8)."""
    dealer = _dealer_with(make_hand, "10H 2D")
    deck = StackedDeck(factory.create_cards("3C 2S 9H"))
    dealer.playTurn(deck)
    assert dealer.hand.calculateValue() == 17
    assert deck.cardsRemaining() == 1           # 9H never drawn


@pytest.mark.boundary
@pytest.mark.parametrize("codes,expected_draws", [("10H 6D", 1), ("10H 7D", 0), ("AH 6D", 0)])
def test_dealer_16_hits_17_stands(make_hand, factory, codes, expected_draws):
    """UT-DL02: hits on 16, stands on hard 17 and soft 17."""
    dealer = _dealer_with(make_hand, codes)
    deck = StackedDeck(factory.create_cards("2C 2S"))
    dealer.playTurn(deck)
    assert 2 - deck.cardsRemaining() == expected_draws


@pytest.mark.sunny
def test_dealer_can_bust(make_hand, factory):
    """UT-DL03: dealer with 16 drawing a 10 busts at 26."""
    dealer = _dealer_with(make_hand, "10H 6D")
    dealer.playTurn(StackedDeck(factory.create_cards("KC")))
    assert dealer.hand.isBust()


@pytest.mark.sunny
def test_dealer_reveals_hole_card(make_hand):
    """UT-DL04: revealHiddenCard() turns every card face up."""
    dealer = _dealer_with(make_hand, "10H 9D")
    dealer.revealHiddenCard()
    assert all(c.faceUp for c in dealer.hand.cards)
