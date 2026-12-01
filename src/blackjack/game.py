"""Game class (class diagram: Game) - controls one player's rounds against the dealer.

The Game has no GUI code (NFR10). The GUI calls:
    startRound(bet) -> playerAction("hit" | "stand" | "double" | "split") -> read results
and shows `lastError` whenever a call returns False.

Player and DatabaseManager are owned by the account/persistence developer. Game only
uses this part of their interface:
    player.getBalance() -> int
    player.placeBet(amount) -> bool      # deducts amount, False if not enough chips
    player.adjustBalance(amount)          # adds chips back (payouts)
    player.stats.update(outcome, payout)
    db.saveHand(player, hand, outcome, payout) -> bool
    db.updateBalance(player)

Saving (NFR5): a database error never crashes or undoes a round. The error is listed in
`saveErrors`, the hand is kept in `pendingSaves`, and it is saved again at the end of the
next round. At most the round in progress can be lost.
"""
from dataclasses import dataclass

# Outcomes (FR9)
BLACKJACK = "blackjack"
WIN = "win"
PUSH = "push"
LOSS = "loss"
BUST = "bust"

# Actions (FR6)
HIT = "hit"
STAND = "stand"
DOUBLE = "double"
SPLIT = "split"
ACTIONS = (HIT, STAND, DOUBLE, SPLIT)

# Game states
BETTING = "betting"
PLAYER_TURN = "player_turn"
ROUND_OVER = "round_over"

MAX_HANDS = 2               # one split per round
DEFAULT_RESHUFFLE_AT = 15   # start a fresh shuffled deck when fewer cards than this remain

RULES_TEXT = """\
Goal: get closer to 21 than the dealer without going over.

Card values: 2-10 = face value. J, Q, K = 10. Ace = 1 or 11, whichever helps the hand.

Round:
  1. Place a bet (you can't bet more than your balance).
  2. You get two cards face up. The dealer gets one face up and one face down.
  3. Hit (take a card), Stand (keep your hand), Double Down (double the bet, take
     exactly one more card - first two cards only), or Split (a pair becomes two
     hands, each with its own bet - once per round).
  4. The dealer reveals the hidden card and hits until reaching 17 or more.

Payouts: Win 1:1. Blackjack (ace + 10-value card on the first two cards) 3:2.
Push (tie) returns your bet. Loss or bust loses your bet.
"""


@dataclass
class RoundResult:
    hand: object
    outcome: str
    payout: int        # net chip change for this hand (+ won, - lost, 0 push)
    explanation: str


class _AutoRefillDeck:
    """Gives the dealer a deck that reshuffles instead of running out mid-round."""

    def __init__(self, game):
        self._game = game

    def draw(self):
        return self._game._draw()


class Game:
    def __init__(self, player, dealer, deck, db, factory=None,
                 reshuffle_threshold: int = DEFAULT_RESHUFFLE_AT):
        if factory is None:
            from .factory import GameFactory
            factory = GameFactory()
        self.player = player
        self.dealer = dealer
        self.deck = deck
        self.db = db
        self.factory = factory
        self.reshuffle_threshold = reshuffle_threshold

        self.hands = []
        self.activeHandIndex = 0
        self.results = []
        self.state = BETTING
        self.lastError = ""
        self.saveErrors = []      # database errors from the last resolveRound() (shown by the GUI)
        self.pendingSaves = []    # hands that failed to save; retried next round

    # ---------- queries for the GUI ----------
    @staticmethod
    def getRules() -> str:
        return RULES_TEXT

    def activeHand(self):
        if self.state != PLAYER_TURN or self.activeHandIndex >= len(self.hands):
            return None
        return self.hands[self.activeHandIndex]

    def availableActions(self) -> list:
        """Actions currently legal for the active hand (GUI enables only these buttons)."""
        hand = self.activeHand()
        if hand is None:
            return []
        return [a for a in ACTIONS if self.validateAction(a, hand, record_error=False)]

    # ---------- round flow ----------
    def validateBet(self, bet) -> bool:
        if self.state == PLAYER_TURN:
            return self._fail("A round is already in progress.")
        if isinstance(bet, bool) or not isinstance(bet, int):
            return self._fail("Bet must be a whole number of chips.")
        if bet <= 0:
            return self._fail("Bet must be greater than 0.")
        if bet > self.player.getBalance():
            return self._fail(f"Bet of {bet} exceeds your balance of {self.player.getBalance()}.")
        return True

    def startRound(self, bet) -> bool:
        """Validate and place the bet, then deal (FR2, FR9)."""
        self.lastError = ""
        if not self.validateBet(bet):
            return False
        if not self.player.placeBet(bet):
            return self._fail("Bet could not be placed.")

        if self.deck.cardsRemaining() < self.reshuffle_threshold:
            self._reshuffle()

        self.hands = [self.factory.create_hand(bet=bet)]
        self.dealer.newHand(self.factory.create_hand())
        self.activeHandIndex = 0
        self.results = []
        self.state = PLAYER_TURN

        self.dealInitialCards()

        # Natural blackjack for either side ends the round immediately.
        if self.hands[0].isBlackjack() or self.dealer.hand.isBlackjack():
            self.hands[0].isStood = True
            self.resolveRound()
        return True

    def dealInitialCards(self) -> None:
        """Player, dealer (up), player, dealer (down)."""
        player_hand = self.hands[0]
        player_hand.addCard(self._draw())
        self.dealer.hand.addCard(self._draw())
        player_hand.addCard(self._draw())
        hole = self._draw()
        hole.faceUp = False
        self.dealer.hand.addCard(hole)

    def validateAction(self, action: str, hand=None, record_error: bool = True) -> bool:
        """Blocks illegal moves (FR7)."""
        fail = self._fail if record_error else (lambda _msg: False)
        if self.state != PLAYER_TURN:
            return fail("No round in progress.")
        if action not in ACTIONS:
            return fail(f"Unknown action: {action}")
        active = self.activeHand()
        if hand is None:
            hand = active
        if hand is not active or hand.isStood:
            return fail("That hand is not in play.")

        if action == DOUBLE:
            if not hand.canDouble():
                return fail("You can only double down on your first two cards.")
            if self.player.getBalance() < hand.bet:
                return fail("Not enough chips to double down.")
        elif action == SPLIT:
            if not hand.canSplit():
                return fail("You can only split a pair of the same rank.")
            if len(self.hands) >= MAX_HANDS:
                return fail("You can only split once per round.")
            if self.player.getBalance() < hand.bet:
                return fail("Not enough chips to split.")
        return True

    def playerAction(self, action: str) -> bool:
        """Single entry point for the GUI's Hit / Stand / Double / Split buttons."""
        self.lastError = ""
        handler = {HIT: self.hit, STAND: self.stand, DOUBLE: self.doubleDown, SPLIT: self.split}.get(action)
        if handler is None:
            return self.validateAction(action)      # records "Unknown action" / "No round" error
        return handler()

    # Each action validates itself, so calling it directly can't skip the rules (defect D1).
    def hit(self, hand=None) -> bool:
        hand = self._handFor(hand)
        if not self.validateAction(HIT, hand):
            return False
        hand.actions.append(HIT)
        hand.addCard(self._draw())
        if hand.calculateValue() >= 21:      # bust, or 21 - nothing left to decide
            self._finishHand(hand)
        return True

    def stand(self, hand=None) -> bool:
        hand = self._handFor(hand)
        if not self.validateAction(STAND, hand):
            return False
        hand.actions.append(STAND)
        self._finishHand(hand)
        return True

    def doubleDown(self, hand=None) -> bool:
        hand = self._handFor(hand)
        if not self.validateAction(DOUBLE, hand):
            return False
        if not self.player.placeBet(hand.bet):
            return self._fail("Not enough chips to double down.")
        hand.actions.append(DOUBLE)
        hand.bet *= 2
        hand.isDoubled = True
        hand.addCard(self._draw())
        self._finishHand(hand)
        return True

    def split(self, hand=None) -> bool:
        hand = self._handFor(hand)
        if not self.validateAction(SPLIT, hand):
            return False
        if not self.player.placeBet(hand.bet):
            return self._fail("Not enough chips to split.")
        hand.actions.append(SPLIT)
        new_hand = self.factory.create_hand(bet=hand.bet, isSplitHand=True)
        new_hand.actions.append(SPLIT)
        new_hand.addCard(hand.cards.pop())
        hand.isSplitHand = True
        self.hands.insert(self.activeHandIndex + 1, new_hand)

        split_aces = hand.cards[0].isAce()
        for h in (hand, new_hand):
            h.addCard(self._draw())
            if split_aces or h.calculateValue() == 21:
                h.isStood = True            # split aces get one card each
        self._advance()
        return True

    def resolveRound(self) -> list:
        """Dealer plays, each hand is scored and paid, everything is saved (FR8-FR10, NFR5).
        Returns the outcome of each player hand, in order.
        Only runs once per round, after every hand is finished (defect D2); otherwise it
        changes nothing and returns the current results."""
        if self.state != PLAYER_TURN or not all(h.isStood for h in self.hands):
            self._fail("The round can't be resolved now.")
            return [r.outcome for r in self.results]

        live = [h for h in self.hands if not h.isBust() and not h.isBlackjack()]
        if live and not self.dealer.hand.isBlackjack():
            self.dealer.playTurn(_AutoRefillDeck(self))
        else:
            self.dealer.revealHiddenCard()

        self.results = []
        for hand in self.hands:
            hand.dealerCards = list(self.dealer.hand.cards)     # saved with the hand history (FR10)
            outcome = self.determineOutcome(hand)
            returned = self.calculatePayout(hand, outcome)
            net = returned - hand.bet
            if returned:
                self.player.adjustBalance(returned)
            self.player.stats.update(outcome, net)
            self.pendingSaves.append((hand, outcome, net))
            self.results.append(RoundResult(hand, outcome, net, self.explainResult(hand, outcome)))

        self.state = ROUND_OVER
        self.saveRound()
        return [r.outcome for r in self.results]

    def saveRound(self) -> bool:
        """Save every unsaved hand (oldest first), then the balance (NFR5).
        Never raises: failures go to saveErrors and unsaved hands stay in pendingSaves."""
        self.saveErrors = []
        still_pending = []
        for hand, outcome, net in self.pendingSaves:
            if not self._safeSave(self.db.saveHand, self.player, hand, outcome, net):
                still_pending.append((hand, outcome, net))
        self.pendingSaves = still_pending
        self._safeSave(self.db.updateBalance, self.player)
        return not self.saveErrors

    # ---------- scoring ----------
    def determineOutcome(self, hand) -> str:
        dealer = self.dealer.hand
        if hand.isBust():
            return BUST
        if hand.isBlackjack():
            return PUSH if dealer.isBlackjack() else BLACKJACK
        if dealer.isBlackjack() or dealer.isBust():
            return LOSS if dealer.isBlackjack() else WIN
        p, d = hand.calculateValue(), dealer.calculateValue()
        if p > d:
            return WIN
        if p < d:
            return LOSS
        return PUSH

    @staticmethod
    def calculatePayout(hand, outcome: str) -> int:
        """Chips returned to the balance (the bet was already deducted when placed).
        Blackjack pays 3:2, rounded down to whole chips."""
        if outcome == BLACKJACK:
            return hand.bet + (hand.bet * 3) // 2
        if outcome == WIN:
            return hand.bet * 2
        if outcome == PUSH:
            return hand.bet
        return 0

    def explainResult(self, hand, outcome: str) -> str:
        """Plain-language explanation shown after the round (FR5)."""
        p = hand.calculateValue()
        dealer = self.dealer.hand
        d = dealer.calculateValue()
        if outcome == BUST:
            return f"You busted with {p}. Bet of {hand.bet} lost."
        if outcome == BLACKJACK:
            return f"Blackjack! Ace and a 10-value card pay 3:2. You won {self.calculatePayout(hand, outcome) - hand.bet}."
        if outcome == PUSH and hand.isBlackjack():
            return "You and the dealer both have blackjack. Push - your bet is returned."
        if outcome == LOSS and dealer.isBlackjack():
            return "Dealer has blackjack. Bet lost."
        if outcome == WIN and dealer.isBust():
            return f"Dealer busted with {d}. Your {p} wins {hand.bet}."
        if outcome == WIN:
            return f"Your {p} beats the dealer's {d}. You won {hand.bet}."
        if outcome == LOSS:
            return f"Dealer's {d} beats your {p}. Bet of {hand.bet} lost."
        return f"You and the dealer both have {p}. Push - your bet is returned."

    # ---------- internals ----------
    def _handFor(self, hand):
        return self.activeHand() if hand is None else hand

    def _safeSave(self, fn, *args) -> bool:
        try:
            if fn(*args) is False:
                raise RuntimeError("save returned False")
            return True
        except Exception as exc:          # any database error: report it, keep playing
            self.saveErrors.append(f"{getattr(fn, '__name__', 'save')}: {exc}")
            return False

    def _finishHand(self, hand) -> None:
        hand.isStood = True
        self._advance()

    def _advance(self) -> None:
        """Move to the next unfinished hand, or resolve the round if none are left."""
        while self.activeHandIndex < len(self.hands) and self.hands[self.activeHandIndex].isStood:
            self.activeHandIndex += 1
        if self.activeHandIndex >= len(self.hands):
            self.resolveRound()

    def _draw(self):
        if self.deck.cardsRemaining() == 0:
            self._reshuffle()
        return self.deck.draw()

    def _reshuffle(self) -> None:
        """New shuffled deck. Mid-round, cards already on the table are left out so no card
        can appear twice (defect D3)."""
        self.deck.reset()
        if self.state == PLAYER_TURN:
            on_table = [c for h in self.hands for c in h.cards] + list(self.dealer.hand.cards)
            self.deck.removeCards(on_table)
        self.deck.shuffle()

    def _fail(self, message: str) -> bool:
        self.lastError = message
        return False
