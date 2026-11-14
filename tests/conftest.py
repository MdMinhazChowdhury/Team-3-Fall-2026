import pytest

from blackjack.factory import GameFactory
from stubs import DatabaseManagerStub, PlayerStub


@pytest.fixture
def factory():
    return GameFactory()


@pytest.fixture
def make_game(factory):
    """make_game("10H 9D 7C 8S ...", balance=1000)

    Deal order: player, dealer up, player, dealer hole, then every later draw in order.
    """
    def _make(codes: str, balance: int = 1000):
        player = PlayerStub(chipBalance=balance)
        db = DatabaseManagerStub()
        game = factory.create_game(
            player, db,
            deck_type="stacked",
            deck_kwargs={"cards": factory.create_cards(codes)},
            reshuffle_threshold=0,
        )
        return game, player, db
    return _make


@pytest.fixture
def make_hand(factory):
    def _make(codes: str, bet: int = 0, isSplitHand: bool = False):
        hand = factory.create_hand(bet=bet, isSplitHand=isSplitHand)
        for card in factory.create_cards(codes):
            hand.addCard(card)
        return hand
    return _make


@pytest.fixture
def snapshot():
    """Everything a rejected call must leave unchanged."""
    def _snap(game, player):
        return (player.getBalance(), game.state, game.deck.cardsRemaining(), game.activeHandIndex,
                [(list(h.cards), h.bet, list(h.actions), h.isStood) for h in game.hands],
                list(game.dealer.hand.cards), [r.outcome for r in game.results])
    return _snap
