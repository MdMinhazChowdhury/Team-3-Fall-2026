"""NFR6 Fairness, NFR7 Portability, NFR10 Maintainability."""
import ast
import random
import sys
from collections import Counter
from pathlib import Path

import pytest

from blackjack.dealer import Dealer
from blackjack.deck import Deck

SRC = Path(__file__).resolve().parents[2] / "src" / "blackjack"
GUI_MODULES = {"pygame", "tkinter", "turtle", "PyQt5", "PyQt6", "PySide6", "wx", "kivy"}
OS_SPECIFIC = {"winreg", "msvcrt", "winsound", "_winapi", "fcntl", "termios", "tty", "pty",
               "grp", "pwd", "resource", "posix", "nt"}


def _imports():
    found = {}
    for path in SRC.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                names = [node.module]
            else:
                continue
            for name in names:
                found.setdefault(name.split(".")[0], set()).add(path.name)
    return found


class DrawOnlyDeck:
    """Gives the dealer draw() and nothing else. Any attempt to look at or reorder cards fails."""
    def __init__(self, cards):
        object.__setattr__(self, "_cards", list(cards))
        object.__setattr__(self, "drawn", [])

    def draw(self):
        card = self._cards.pop(0)
        self.drawn.append(card)
        return card

    def __getattr__(self, name):
        raise AssertionError(f"dealer accessed deck.{name}")

    def __setattr__(self, name, value):
        raise AssertionError(f"dealer modified deck.{name}")


@pytest.mark.sunny
def test_dealer_only_draws_from_top(make_hand, factory):
    """FA-01 (NFR6): the dealer's turn works with a deck that only allows draw(); it never reads,
    counts, or reorders undealt cards, and takes cards strictly in order from the top."""
    hand = make_hand("10H 2D")
    hand.cards[1].faceUp = False
    deck = DrawOnlyDeck(factory.create_cards("3C 2S 9H KD"))
    Dealer(hand).playTurn(deck)
    assert deck.drawn == factory.create_cards("3C 2S")


@pytest.mark.sunny
def test_every_card_every_position_uniform():
    """FA-02 (NFR6): chi-square test over 52,000 shuffles: the Ace of Spades is equally likely to land
    in each of the 52 positions (statistic below the 0.1% critical value of 87.97 for 51 df)."""
    rng = random.Random(77)
    counts = Counter()
    trials = 52_000
    for _ in range(trials):
        deck = Deck(rng=rng)
        deck.shuffle()
        counts[next(i for i, c in enumerate(deck.cards) if c.rank == 1 and c.suit == "S")] += 1
    expected = trials / 52
    chi2 = sum((counts[i] - expected) ** 2 / expected for i in range(52))
    assert chi2 < 87.97


@pytest.mark.sunny
def test_no_gui_imports():
    """MT-01 (NFR10): no module in src/blackjack imports a GUI library."""
    assert not (set(_imports()) & GUI_MODULES)


@pytest.mark.sunny
def test_standard_library_only_and_no_os_specific():
    """MT-02 (NFR7): src/blackjack imports only the Python standard library and nothing tied to
    Windows, macOS, or Linux."""
    imports = set(_imports()) - {"blackjack"}
    assert imports <= set(sys.stdlib_module_names), imports - set(sys.stdlib_module_names)
    assert not (imports & OS_SPECIFIC)
