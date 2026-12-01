"""Play the game logic in the terminal (no GUI, no database).

    python tools/play_cli.py
    python tools/play_cli.py --balance 500
"""
import argparse
import sys

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1] / "src"))
from blackjack import GameFactory  # noqa: E402


class _Stats:
    def __init__(self):
        self.hands = self.wins = self.net = 0

    def update(self, outcome, payout):
        self.hands += 1
        self.wins += outcome in ("win", "blackjack")
        self.net += payout


class _Player:
    """In-memory stand-in for the real Player class."""
    def __init__(self, balance):
        self.username = "you"
        self.chipBalance = balance
        self.stats = _Stats()

    def getBalance(self):
        return self.chipBalance

    def placeBet(self, amount):
        if 0 < amount <= self.chipBalance:
            self.chipBalance -= amount
            return True
        return False

    def adjustBalance(self, amount):
        self.chipBalance += amount


class _NoDB:
    def saveHand(self, player, hand, outcome, payout):
        return True

    def updateBalance(self, player):
        pass


KEYS = {"h": "hit", "s": "stand", "d": "double", "p": "split"}


def show(game):
    d = game.dealer.hand
    shown = d.calculateValue() if all(c.faceUp for c in d.cards) else f"{d.visibleValue()} + ?"
    print(f"  Dealer: {d.cards}  ({shown})")
    for i, h in enumerate(game.hands):
        marker = "->" if h is game.activeHand() else "  "
        label = f"Hand {i + 1}" if len(game.hands) > 1 else "You"
        print(f"{marker}{label}: {h.cards}  ({h.calculateValue()})  bet {h.bet}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--balance", type=int, default=1000)
    args = ap.parse_args()

    player = _Player(args.balance)
    game = GameFactory().create_game(player, _NoDB())
    print("Blackjack. Type 'r' at the bet prompt for rules, 'q' to quit.\n")

    while True:
        raw = input(f"Balance {player.getBalance()}. Bet: ").strip().lower()
        if raw in ("q", "quit"):
            break
        if raw == "r":
            print(game.getRules())
            continue
        try:
            bet = int(raw)
        except ValueError:
            print("  Enter a whole number.")
            continue
        if not game.startRound(bet):
            print(f"  {game.lastError}")
            continue

        while game.state == "player_turn":
            show(game)
            options = "  ".join(f"[{k}]{a[1:]}" for k, a in KEYS.items() if a in game.availableActions())
            choice = input(f"  {options} > ").strip().lower()
            action = KEYS.get(choice, choice)
            if not game.playerAction(action):
                print(f"  {game.lastError}")

        show(game)
        for r in game.results:
            print(f"  {r.outcome.upper()}: {r.explanation}")
        for err in game.saveErrors:
            print(f"  Warning - could not save: {err}")
        print()
        if player.getBalance() == 0:
            print("Out of chips.")
            break

    s = player.stats
    if s.hands:
        print(f"Hands: {s.hands}  Win rate: {s.wins / s.hands:.0%}  Net: {s.net:+}")


if __name__ == "__main__":
    main()
