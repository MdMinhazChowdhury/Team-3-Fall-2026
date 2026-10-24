"""Unit tests: Game methods in isolation (Player and DatabaseManager are stubs)."""
import pytest

from blackjack.game import BLACKJACK, BUST, LOSS, PUSH, WIN, Game


# ---------- calculatePayout (FR9) ----------
@pytest.mark.sunny
@pytest.mark.parametrize("outcome,returned", [(WIN, 200), (BLACKJACK, 250), (PUSH, 100), (LOSS, 0), (BUST, 0)])
def test_calculate_payout(make_hand, outcome, returned):
    """UT-G01: chips returned for a 100 bet: win 1:1, blackjack 3:2, push = bet, loss/bust = 0."""
    assert Game.calculatePayout(make_hand("10H 9D", bet=100), outcome) == returned


@pytest.mark.boundary
@pytest.mark.parametrize("bet,returned", [(25, 62), (1, 2), (2, 5)])
def test_blackjack_payout_rounds_down(make_hand, bet, returned):
    """UT-G02: odd 3:2 payouts round down to whole chips (25 -> 25 + 37)."""
    assert Game.calculatePayout(make_hand("AH KD", bet=bet), BLACKJACK) == returned


# ---------- determineOutcome ----------
@pytest.mark.boundary
@pytest.mark.parametrize("player,dealer,expected", [
    ("10H 9D", "10C 8S", WIN),
    ("10H 7D", "10C 8S", LOSS),
    ("10H 8D", "10C 8S", PUSH),
    ("10H 8D 5C", "10C 8S", BUST),
    ("10H 8D", "10C 6S 9D", WIN),          # dealer bust
    ("10H 6D 9C", "10C 6S 9D", BUST),      # both bust: player loses
    ("AH KD", "10C 9S", BLACKJACK),
    ("AH KD", "AC QS", PUSH),
    ("10H 9D 2C", "AC QS", LOSS),          # dealer blackjack beats 21
])
def test_determine_outcome(make_game, make_hand, player, dealer, expected):
    """UT-G03: every outcome case, including both-bust and blackjack vs 21."""
    game, _, _ = make_game("")
    game.dealer.hand = make_hand(dealer)
    assert game.determineOutcome(make_hand(player)) == expected


# ---------- validateBet (FR2) ----------
@pytest.mark.sunny
def test_valid_bet(make_game):
    """UT-G04: a bet within the balance is accepted."""
    game, _, _ = make_game("", balance=500)
    assert game.validateBet(100)


@pytest.mark.boundary
def test_bet_equal_to_balance_allowed(make_game):
    """UT-G05: betting the exact balance is allowed."""
    game, _, _ = make_game("", balance=500)
    assert game.validateBet(500)


@pytest.mark.rainy
@pytest.mark.parametrize("bet", [501, 0, -25, 10.5, "50", None, True])
def test_invalid_bets_rejected(make_game, bet):
    """UT-G06: over balance, zero, negative, non-integer, and non-numeric bets are rejected."""
    game, _, _ = make_game("", balance=500)
    assert not game.validateBet(bet)
    assert game.lastError


@pytest.mark.rainy
def test_zero_balance_cannot_bet(make_game):
    """UT-G07: a player with 0 chips can't bet anything."""
    game, _, _ = make_game("", balance=0)
    assert not game.validateBet(1)


# ---------- validateAction (FR7) ----------
@pytest.mark.rainy
def test_action_before_round_rejected(make_game):
    """UT-G08: actions are blocked when no round is in progress."""
    game, _, _ = make_game("")
    assert not game.playerAction("hit")
    assert "No round" in game.lastError


@pytest.mark.rainy
def test_unknown_action_rejected(make_game):
    """UT-G09: unknown action names are rejected."""
    game, _, _ = make_game("10H 7C 6D 9S")
    game.startRound(10)
    assert not game.playerAction("surrender")


@pytest.mark.sunny
def test_explanations_mention_totals(make_game, make_hand):
    """UT-G10 (FR5): explanation compares the player's total to the dealer's."""
    game, _, _ = make_game("")
    game.dealer.hand = make_hand("10C 8S")
    text = game.explainResult(make_hand("10H 9D", bet=50), WIN)
    assert "19" in text and "18" in text


@pytest.mark.sunny
def test_rules_text_available():
    """UT-G11 (FR1): rules and card values are available to the GUI."""
    rules = Game.getRules()
    assert "Ace" in rules and "3:2" in rules and "17" in rules
