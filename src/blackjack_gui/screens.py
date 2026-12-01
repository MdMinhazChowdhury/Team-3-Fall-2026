"""All screens. Each one is a Frame; App.show() raises it and calls on_show()."""
import tkinter as tk
from datetime import datetime
from tkinter import ttk

from blackjack import Game, Player, User
from blackjack.accounts import validate_password, validate_username

from . import theme
from .cards import CARD_H, CARD_W, draw_card, pretty_codes

CHIPS = (25, 50, 100)
OUTCOME_TITLES = {"win": "WIN", "blackjack": "BLACKJACK!", "push": "PUSH", "loss": "LOSS", "bust": "BUST"}


class Screen(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self.build()

    # subclasses override these
    def build(self): ...
    def on_show(self, message=""): ...
    def handle_key(self, event): ...

    # ---------- helpers ----------
    def button(self, parent, text, command, width=14, **kw):
        return tk.Button(parent, text=text, command=command, width=width, font=theme.BUTTON,
                         bg=theme.BUTTON_BG, fg=theme.BUTTON_FG, activebackground="#ffffff",
                         disabledforeground=theme.BUTTON_DISABLED_FG, relief="raised", bd=2,
                         highlightthickness=3, highlightcolor=theme.ACCENT, takefocus=1, cursor="hand2", **kw)

    def label(self, parent, text="", font=theme.BODY, fg=theme.TEXT, **kw):
        return tk.Label(parent, text=text, font=font, fg=fg, **kw)

    def entry(self, parent, show=None):
        return tk.Entry(parent, font=theme.BODY, width=26, show=show, bg=theme.ENTRY_BG, fg="#111111",
                        insertbackground="#111111", highlightthickness=3, highlightcolor=theme.ACCENT)

    def recolor(self, color):
        """Paint the table color onto every frame/label/canvas in the screen."""
        self.current_bg = color
        stack = [self]
        while stack:
            w = stack.pop()
            if isinstance(w, (tk.Frame, tk.Label, tk.Canvas)) and not getattr(w, "keep_bg", False):
                w.configure(bg=color)
            stack.extend(w.winfo_children())

    def centered(self):
        """A frame centered in the screen for simple form/menu layouts."""
        box = tk.Frame(self)
        box.place(relx=0.5, rely=0.45, anchor="center")
        return box


# ======================================================================
class StartScreen(Screen):
    def build(self):
        box = self.centered()
        self.label(box, "Blackjack Simulator", theme.TITLE, theme.ACCENT).pack(pady=(0, 6))
        self.label(box, "Practice blackjack with virtual chips. No ads, no real money.", theme.BODY,
                   theme.MUTED).pack(pady=(0, 30))
        self.login_btn = self.button(box, "Login", lambda: self.app.show("login"))
        self.login_btn.pack(pady=6)
        self.button(box, "Register", lambda: self.app.show("register")).pack(pady=6)
        self.button(box, "Rules", lambda: self.app.show("rules")).pack(pady=6)
        self.button(box, "Quit", self.app.close).pack(pady=6)
        self.message = self.label(box, "", theme.BODY, theme.SUCCESS)
        self.message.pack(pady=12)

    def on_show(self, message=""):
        self.message.configure(text=message)
        self.login_btn.focus_set()


class LoginScreen(Screen):
    def build(self):
        box = self.centered()
        self.label(box, "Login", theme.HEADING, theme.ACCENT).grid(row=0, column=0, columnspan=2, pady=(0, 20))
        self.label(box, "Username").grid(row=1, column=0, sticky="e", padx=8, pady=6)
        self.username = self.entry(box)
        self.username.grid(row=1, column=1, pady=6)
        self.label(box, "Password").grid(row=2, column=0, sticky="e", padx=8, pady=6)
        self.password = self.entry(box, show="•")      # masked (NFR4)
        self.password.grid(row=2, column=1, pady=6)
        self.error = self.label(box, "", theme.BODY, theme.ERROR, wraplength=420)
        self.error.grid(row=3, column=0, columnspan=2, pady=10)
        row = tk.Frame(box)
        row.grid(row=4, column=0, columnspan=2)
        self.submit_btn = self.button(row, "Login", self.submit)
        self.submit_btn.pack(side="left", padx=6)
        self.button(row, "Back", lambda: self.app.show("start")).pack(side="left", padx=6)
        for e in (self.username, self.password):
            e.bind("<Return>", lambda _e: self.submit())

    def on_show(self, message=""):
        self.username.delete(0, "end")
        self.password.delete(0, "end")
        self.error.configure(text=message)
        self.username.focus_set()

    def submit(self):
        username, password = self.username.get().strip(), self.password.get()
        self.password.delete(0, "end")
        if not username or not password:
            self.error.configure(text="Enter your username and password.")
            return
        user, error = User.login(self.app.db, username, password)
        if user is None:
            self.error.configure(text=error)
            self.password.focus_set()
            return
        self.app.start_session(user)


class RegisterScreen(Screen):
    def build(self):
        box = self.centered()
        self.label(box, "Create Account", theme.HEADING, theme.ACCENT).grid(row=0, column=0, columnspan=2,
                                                                            pady=(0, 20))
        self.fields = {}
        for i, (key, text, show) in enumerate([("username", "Username", None),
                                               ("password", "Password", "•"),
                                               ("confirm", "Confirm password", "•")], start=1):
            self.label(box, text).grid(row=i, column=0, sticky="e", padx=8, pady=6)
            e = self.entry(box, show=show)
            e.grid(row=i, column=1, pady=6)
            e.bind("<Return>", lambda _e: self.submit())
            self.fields[key] = e
        self.label(box, "3-20 letters, numbers, or _  •  password 8+ characters", theme.SMALL,
                   theme.MUTED).grid(row=4, column=0, columnspan=2)
        self.error = self.label(box, "", theme.BODY, theme.ERROR, wraplength=440)
        self.error.grid(row=5, column=0, columnspan=2, pady=10)
        row = tk.Frame(box)
        row.grid(row=6, column=0, columnspan=2)
        self.submit_btn = self.button(row, "Create Account", self.submit, width=16)
        self.submit_btn.pack(side="left", padx=6)
        self.button(row, "Back", lambda: self.app.show("start")).pack(side="left", padx=6)

    def on_show(self, message=""):
        for e in self.fields.values():
            e.delete(0, "end")
        self.error.configure(text=message)
        self.fields["username"].focus_set()

    def validate(self):
        """Client-side checks before anything touches the database."""
        username = self.fields["username"].get().strip()
        password, confirm = self.fields["password"].get(), self.fields["confirm"].get()
        if not username or not password or not confirm:
            return "Fill in every field."
        error = validate_username(username) or validate_password(password)
        if error:
            return error
        if password != confirm:
            return "Passwords don't match."
        return ""

    def submit(self):
        error = self.validate()
        if error:
            self.error.configure(text=error)
            return
        username, password = self.fields["username"].get().strip(), self.fields["password"].get()
        user, error = User.register(self.app.db, username, password)
        if user is None:
            self.error.configure(text=error)
            return
        user, error = User.login(self.app.db, username, password)
        for e in self.fields.values():
            e.delete(0, "end")
        self.app.start_session(user)


class MainMenu(Screen):
    def build(self):
        box = self.centered()
        self.welcome = self.label(box, "", theme.HEADING, theme.ACCENT)
        self.welcome.pack(pady=(0, 4))
        self.balance = self.label(box, "", theme.BODY, theme.TEXT)
        self.balance.pack(pady=(0, 24))
        self.buttons = tk.Frame(box)
        self.buttons.pack()
        self.message = self.label(box, "", theme.BODY, theme.ERROR, wraplength=460)
        self.message.pack(pady=14)

    def on_show(self, message=""):
        user = self.app.user
        self.welcome.configure(text=f"Welcome, {user.username}")
        for w in self.buttons.winfo_children():
            w.destroy()
        items = []
        if isinstance(user, Player):
            self.balance.configure(text=f"Balance: {user.getBalance():,} chips")
            items += [("Play", self.play), ("Stats", lambda: self.app.show("stats")),
                      ("Settings", lambda: self.app.show("settings"))]
        else:
            self.balance.configure(text="Administrator")
            items += [("Admin Panel", lambda: self.app.show("admin"))]
        items += [("Rules", lambda: self.app.show("rules")), ("Logout", self.app.logout)]
        for text, cmd in items:
            self.button(self.buttons, text, cmd, width=16).pack(pady=6)
        self.recolor(self.app.table_color())
        self.message.configure(text=message)
        self.buttons.winfo_children()[0].focus_set()

    def play(self):
        if self.app.user.getBalance() <= 0 and self.app.game.state != "player_turn":
            self.message.configure(text="You're out of chips. Ask an admin to reset your balance.")
            return
        self.app.show("table")


class RulesScreen(Screen):
    def build(self):
        self.label(self, "Rules and Card Values", theme.HEADING, theme.ACCENT).pack(pady=(30, 10))
        self.text = tk.Text(self, font=theme.BODY, width=78, height=20, wrap="word", bg="#ffffff",
                            fg="#111111", relief="flat", padx=16, pady=12)
        self.text.insert("1.0", Game.getRules())
        self.text.configure(state="disabled")
        self.text.pack(pady=10)
        self.back_btn = self.button(self, "Back", self.back)
        self.back_btn.pack(pady=10)

    def on_show(self, message=""):
        self.back_btn.focus_set()

    def back(self):
        self.app.show("menu" if self.app.user else "start")

    def handle_key(self, event):
        if event.keysym == "Escape":
            self.back()


# ======================================================================
class TableScreen(Screen):
    """Betting and game table (FR2, FR5-FR9)."""

    def build(self):
        top = tk.Frame(self)
        top.pack(fill="x", padx=16, pady=(10, 0))
        self.balance_lbl = self.label(top, "", theme.BODY_BOLD)
        self.balance_lbl.pack(side="left")
        self.bet_lbl = self.label(top, "", theme.BODY_BOLD, theme.ACCENT)
        self.bet_lbl.pack(side="left", padx=30)
        self.menu_btn = self.button(top, "Menu (Esc)", self.to_menu, width=11)
        self.menu_btn.pack(side="right")
        self.button(top, "Rules", lambda: self.app.show("rules"), width=8).pack(side="right", padx=8)

        self.canvas = tk.Canvas(self, highlightthickness=0, height=440)
        self.canvas.pack(fill="both", expand=True, padx=16)

        act_row = tk.Frame(self)
        act_row.pack(pady=(4, 6))
        self.action_btns = {}
        for action, text in (("hit", "Hit [H]"), ("stand", "Stand [S]"), ("double", "Double [D]"),
                             ("split", "Split [P]")):
            b = self.button(act_row, text, lambda a=action: self.act(a), width=11)
            b.pack(side="left", padx=6)
            self.action_btns[action] = b

        bet_row = tk.Frame(self)
        bet_row.pack(pady=(4, 2))
        self.chip_btns = []
        for i, value in enumerate(CHIPS, start=1):
            bg, fg = theme.CHIP_COLORS[value]
            b = tk.Button(bet_row, text=f"{value}  [{i}]", width=8, font=theme.BUTTON, bg=bg, fg=fg,
                          activebackground=bg, activeforeground=fg, disabledforeground="#9a9a9a",
                          relief="raised", bd=3, highlightthickness=3, highlightcolor=theme.ACCENT,
                          command=lambda v=value: self.add_chip(v), cursor="hand2")
            b.pack(side="left", padx=4)
            self.chip_btns.append(b)
        self.clear_btn = self.button(bet_row, "Clear [C]", self.clear_bet, width=10)
        self.clear_btn.pack(side="left", padx=(16, 4))
        self.deal_btn = self.button(bet_row, "Bet [Enter]", self.deal, width=12)
        self.deal_btn.pack(side="left", padx=4)

        self.hint = self.label(self, "Keys: 1/2/3 add chips • C clear • Enter bet • "
                                     "H hit • S stand • D double • P split • Esc menu",
                               theme.SMALL, theme.MUTED)
        self.hint.pack(pady=(2, 8))
        self.pending_bet = 0
        self.message = ""
        self.message_color = theme.TEXT
        self.canvas.bind("<Configure>", lambda _e: self.render())

    # ---------- state ----------
    @property
    def game(self):
        return self.app.game

    def on_show(self, message=""):
        if self.game.state != "player_turn":
            self.pending_bet = min(self.pending_bet, self.app.user.getBalance())
            self.set_message(message or "Click chips to build a bet, then press Bet.")
        self.render()
        self.deal_btn.focus_set()

    def set_message(self, text, color=theme.TEXT):
        self.message, self.message_color = text, color

    # ---------- betting ----------
    def add_chip(self, value):
        if self.game.state == "player_turn":
            return
        if self.pending_bet + value > self.app.user.getBalance():
            self.set_message(f"Insufficient chips. Your balance is {self.app.user.getBalance():,}.", theme.ERROR)
        else:
            self.pending_bet += value
            self.set_message("Press Bet when you're ready.")
        self.render()

    def clear_bet(self):
        if self.game.state != "player_turn":
            self.pending_bet = 0
            self.set_message("Bet cleared.")
            self.render()

    def deal(self):
        if self.game.state == "player_turn":
            return
        if self.pending_bet <= 0:
            self.set_message("Add chips to place a bet.", theme.ERROR)
        elif not self.game.startRound(self.pending_bet):
            self.set_message(self.game.lastError, theme.ERROR)
        else:
            self.after_action()
        self.render()

    # ---------- actions ----------
    def act(self, action):
        if not self.game.playerAction(action):
            self.set_message(self.game.lastError, theme.ERROR)
        else:
            self.after_action()
        self.render()

    def after_action(self):
        game = self.game
        if game.state == "player_turn":
            hand = game.activeHand()
            prefix = f"Hand {game.activeHandIndex + 1}: " if len(game.hands) > 1 else ""
            self.set_message(f"{prefix}You have {hand.calculateValue()}. Hit, stand, double, or split?")
            return
        lines = []
        for i, r in enumerate(game.results, start=1):
            label = f"Hand {i} – " if len(game.results) > 1 else ""
            sign = f"{r.payout:+,}" if r.payout else "±0"
            lines.append(f"{label}{OUTCOME_TITLES[r.outcome]} ({sign}): {r.explanation}")
        if game.saveErrors:
            lines.append("Warning: could not save game. It will be saved after the next round.")
        balance = self.app.user.getBalance()
        if balance <= 0:
            lines.append("You're out of chips. Ask an admin to reset your balance.")
        self.pending_bet = min(self.pending_bet, balance)     # same bet again by default
        wins = sum(r.payout for r in game.results)
        self.set_message("\n".join(lines), theme.SUCCESS if wins > 0 else theme.ERROR if wins < 0 else theme.TEXT)

    def to_menu(self):
        if self.game.state == "player_turn":
            self.set_message("Finish the hand before leaving the table.", theme.ERROR)
            self.render()
            return
        self.app.show("menu")

    def handle_key(self, event):
        key = event.keysym.lower()
        mapping = {"1": lambda: self.add_chip(25), "2": lambda: self.add_chip(50), "3": lambda: self.add_chip(100),
                   "c": self.clear_bet, "return": self.deal, "kp_enter": self.deal, "escape": self.to_menu,
                   "h": lambda: self.act("hit"), "s": lambda: self.act("stand"),
                   "d": lambda: self.act("double"), "p": lambda: self.act("split")}
        if key in mapping:
            if key in ("h", "s", "d", "p") and key_action(key) not in self.game.availableActions():
                return
            mapping[key]()

    # ---------- drawing ----------
    def render(self):
        if self.app.game is None or not self.winfo_exists():
            return
        game, player = self.game, self.app.user
        in_round = game.state == "player_turn"
        self.balance_lbl.configure(text=f"Balance: {player.getBalance():,}")
        on_table = sum(h.bet for h in game.hands) if in_round else self.pending_bet
        self.bet_lbl.configure(text=f"{'Bet on table' if in_round else 'Bet'}: {on_table:,}")

        state = "disabled" if in_round else "normal"
        for b in self.chip_btns + [self.clear_btn, self.deal_btn]:
            b.configure(state=state)
        self.menu_btn.configure(state=state)
        available = game.availableActions()
        for action, b in self.action_btns.items():
            b.configure(state="normal" if action in available else "disabled")

        c = self.canvas
        c.delete("all")
        width = max(c.winfo_width(), 800)
        back = player.settings["card_back"]

        # dealer
        dealer = game.dealer.hand
        if dealer.cards:
            hidden = any(not card.faceUp for card in dealer.cards)
            total = f"{dealer.visibleValue()} + ?" if hidden else str(dealer.calculateValue())
            c.create_text(width / 2, 18, text=f"Dealer: {total}", fill=theme.TEXT, font=theme.BODY_BOLD)
            self._draw_row(dealer.cards, width / 2, 36, back)
        else:
            c.create_text(width / 2, 18, text="Dealer", fill=theme.TEXT, font=theme.BODY_BOLD)

        # message
        c.create_text(width / 2, 205, text=self.message, fill=self.message_color, font=theme.BODY_BOLD,
                      width=width - 80, justify="center")

        # player hands
        hands = game.hands
        if hands:
            slot = width / len(hands)
            for i, hand in enumerate(hands):
                cx = slot * i + slot / 2
                active = in_round and i == game.activeHandIndex
                label = f"Hand {i + 1}" if len(hands) > 1 else "You"
                text = f"{label}: {hand.calculateValue()}   (bet {hand.bet:,})"
                c.create_text(cx, 270, text=text, fill=theme.ACCENT if active else theme.TEXT,
                              font=theme.BODY_BOLD)
                x0, x1 = self._draw_row(hand.cards, cx, 290, back)
                if active and len(hands) > 1:
                    c.create_rectangle(x0 - 8, 282, x1 + 8, 290 + CARD_H + 8, outline=theme.ACCENT, width=3)

    def _draw_row(self, cards, center_x, y, back):
        step = CARD_W + 10 if len(cards) <= 5 else CARD_W - 25
        total = step * (len(cards) - 1) + CARD_W
        x = center_x - total / 2
        start = x
        for card in cards:
            draw_card(self.canvas, x, y, card, back)
            x += step
        return start, start + total


def _signed(n):
    return f"{n:+,}" if n else "0"


def key_action(key):
    return {"h": "hit", "s": "stand", "d": "double", "p": "split"}[key]


# ======================================================================
class StatsScreen(Screen):
    ROWS = [("balance", "Balance"), ("handsPlayed", "Hands played"), ("wins", "Wins"), ("losses", "Losses"),
            ("pushes", "Pushes"), ("blackjacks", "Blackjacks"), ("busts", "Busts"), ("winRate", "Win rate"),
            ("netChips", "Net chips"), ("avg_bet", "Average bet"), ("biggest_win", "Biggest win"),
            ("biggest_loss", "Biggest loss"), ("doubles", "Double downs (won)"), ("splits", "Split hands")]

    def build(self):
        self.label(self, "Player Statistics", theme.HEADING, theme.ACCENT).pack(pady=(40, 6))
        self.empty = self.label(self, "", theme.BODY, theme.MUTED)
        self.empty.pack(pady=(0, 10))
        grid = tk.Frame(self)
        grid.pack()
        self.values = {}
        for i, (key, text) in enumerate(self.ROWS):
            col = (i // 7) * 2
            self.label(grid, text + ":", theme.BODY, theme.MUTED).grid(row=i % 7, column=col, sticky="e",
                                                                       padx=(30, 8), pady=5)
            v = self.label(grid, "", theme.BODY_BOLD)
            v.grid(row=i % 7, column=col + 1, sticky="w", padx=(0, 30), pady=5)
            self.values[key] = v
        row = tk.Frame(self)
        row.pack(pady=30)
        self.history_btn = self.button(row, "Recent Games", lambda: self.app.show("history"), width=16)
        self.history_btn.pack(side="left", padx=6)
        self.button(row, "Back", lambda: self.app.show("menu")).pack(side="left", padx=6)

    def on_show(self, message=""):
        player = self.app.user
        s = self.app.db.getStats(player)
        extra = self.app.db.getExtraStats(player)
        played = s.handsPlayed
        self.empty.configure(text="" if played else "No games played yet.")
        values = {
            "balance": f"{player.getBalance():,}", "handsPlayed": played, "wins": s.wins, "losses": s.losses,
            "pushes": s.pushes, "blackjacks": s.blackjacks, "busts": s.busts,
            "winRate": f"{s.getWinRate():.1%}" if played else "—",
            "netChips": _signed(s.netChips), "avg_bet": f"{extra['avg_bet']:,.0f}" if played else "—",
            "biggest_win": _signed(max(extra["biggest_win"], 0)), "biggest_loss": _signed(min(extra["biggest_loss"], 0)),
            "doubles": f"{extra['doubles']} ({extra['double_wins']})", "splits": extra["splits"],
        }
        for key, v in values.items():
            self.values[key].configure(text=str(v))
        self.history_btn.focus_set()

    def handle_key(self, event):
        if event.keysym == "Escape":
            self.app.show("menu")


class HistoryScreen(Screen):
    COLUMNS = (("played_at", "Date", 140), ("bet", "Bet", 60), ("player_cards", "Your cards", 170),
               ("dealer_cards", "Dealer cards", 170), ("actions", "Actions", 130), ("outcome", "Outcome", 90),
               ("payout", "Payout", 70))

    def build(self):
        self.label(self, "Recent Games", theme.HEADING, theme.ACCENT).pack(pady=(30, 6))
        self.empty = self.label(self, "", theme.BODY, theme.MUTED)
        self.empty.pack()
        frame = tk.Frame(self)
        frame.pack(fill="both", expand=True, padx=30, pady=10)
        self.tree = ttk.Treeview(frame, columns=[c[0] for c in self.COLUMNS], show="headings", height=16)
        for key, text, width in self.COLUMNS:
            self.tree.heading(key, text=text)
            self.tree.column(key, width=width, anchor="center")
        scroll = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.back_btn = self.button(self, "Back", lambda: self.app.show("stats"))
        self.back_btn.pack(pady=(4, 20))

    def on_show(self, message=""):
        self.tree.delete(*self.tree.get_children())
        rows = self.app.db.getHandHistory(self.app.user, limit=200)
        for r in rows:
            when = datetime.fromisoformat(r["played_at"]).astimezone().strftime("%m/%d %I:%M %p")
            self.tree.insert("", "end", values=(
                when, r["bet"], pretty_codes(r["player_cards"]), pretty_codes(r["dealer_cards"]),
                r["actions"].replace(",", ", ") or "—", r["outcome"].capitalize(), _signed(r["payout"])))
        self.empty.configure(text="" if rows else "No games played yet.")
        self.back_btn.focus_set()

    def handle_key(self, event):
        if event.keysym == "Escape":
            self.app.show("stats")


class SettingsScreen(Screen):
    """Card back and table color, saved to the account (NFR1)."""

    def build(self):
        self.label(self, "Settings", theme.HEADING, theme.ACCENT).pack(pady=(40, 20))
        body = tk.Frame(self)
        body.pack()
        self.card_back = tk.StringVar()
        self.table_color = tk.StringVar()
        for col, (title, var, options) in enumerate([("Card back", self.card_back, theme.CARD_BACKS),
                                                     ("Table color", self.table_color, theme.TABLE_COLORS)]):
            box = tk.Frame(body)
            box.grid(row=0, column=col, padx=40, sticky="n")
            self.label(box, title, theme.BODY_BOLD).pack(anchor="w", pady=(0, 6))
            for name, color in options.items():
                row = tk.Frame(box)
                row.pack(anchor="w", pady=3)
                swatch = tk.Label(row, width=3, bg=color, relief="solid", bd=1)
                swatch.keep_bg = True
                swatch.pack(side="left", padx=(0, 8))
                tk.Radiobutton(row, text=name, value=name, variable=var, font=theme.BODY, indicatoron=0,
                               width=10, bg=theme.BUTTON_BG, fg=theme.BUTTON_FG, selectcolor=theme.ACCENT,
                               activebackground="#ffffff", highlightthickness=2, highlightcolor=theme.ACCENT,
                               command=self.preview).pack(side="left")
        self.preview_canvas = tk.Canvas(body, width=110, height=140, highlightthickness=0)
        self.preview_canvas.grid(row=0, column=2, padx=30)
        self.message = self.label(self, "", theme.BODY, theme.SUCCESS)
        self.message.pack(pady=14)
        row = tk.Frame(self)
        row.pack()
        self.save_btn = self.button(row, "Save", self.save)
        self.save_btn.pack(side="left", padx=6)
        self.button(row, "Back", lambda: self.app.show("menu")).pack(side="left", padx=6)

    def on_show(self, message=""):
        s = self.app.user.settings
        self.card_back.set(s["card_back"])
        self.table_color.set(s["table_color"])
        self.message.configure(text=message)
        self.preview()
        self.save_btn.focus_set()

    def preview(self):
        from blackjack import Card
        self.recolor(theme.TABLE_COLORS[self.table_color.get()])
        c = self.preview_canvas
        c.delete("all")
        draw_card(c, 15, 12, Card(1, "S", faceUp=False), self.card_back.get())

    def save(self):
        player = self.app.user
        player.settings = {"card_back": self.card_back.get(), "table_color": self.table_color.get()}
        self.app.db.saveUser(player)
        self.message.configure(text="Settings saved.")

    def handle_key(self, event):
        if event.keysym == "Escape":
            self.app.show("menu")


# ======================================================================
class AdminScreen(Screen):
    """Search a player, unlock an account, set a balance. Every change is logged with the
    admin's name and a timestamp."""

    def build(self):
        top = tk.Frame(self)
        top.pack(fill="x", padx=24, pady=(20, 0))
        self.label(top, "Admin Panel", theme.HEADING, theme.ACCENT).pack(side="left")
        self.button(top, "Logout", self.app.logout, width=10).pack(side="right")
        self.button(top, "Rules", lambda: self.app.show("rules"), width=8).pack(side="right", padx=8)

        search = tk.Frame(self)
        search.pack(fill="x", padx=24, pady=(16, 4))
        self.label(search, "Username").pack(side="left")
        self.search_entry = self.entry(search)
        self.search_entry.pack(side="left", padx=8)
        self.search_entry.bind("<Return>", lambda _e: self.search())
        self.button(search, "Search", self.search, width=10).pack(side="left")

        info = tk.Frame(self)
        info.pack(fill="x", padx=24, pady=8)
        self.info = self.label(info, "Search for a player to view their account.", theme.BODY_BOLD, justify="left")
        self.info.pack(side="left")
        actions = tk.Frame(self)
        actions.pack(fill="x", padx=24)
        self.unlock_btn = self.button(actions, "Unlock", self.unlock, width=10)
        self.unlock_btn.pack(side="left")
        self.label(actions, "New balance").pack(side="left", padx=(24, 8))
        self.balance_entry = self.entry(actions)
        self.balance_entry.configure(width=12)
        self.balance_entry.pack(side="left")
        self.balance_entry.bind("<Return>", lambda _e: self.set_balance())
        self.set_btn = self.button(actions, "Set Balance", self.set_balance, width=12)
        self.set_btn.pack(side="left", padx=8)
        self.message = self.label(self, "", theme.BODY)
        self.message.pack(anchor="w", padx=24, pady=6)

        lists = tk.Frame(self)
        lists.pack(fill="both", expand=True, padx=24, pady=(0, 16))
        lists.columnconfigure(0, weight=1)
        lists.columnconfigure(1, weight=2)
        lists.rowconfigure(1, weight=1)
        self.label(lists, "Players", theme.BODY_BOLD).grid(row=0, column=0, sticky="w")
        self.label(lists, "Admin log", theme.BODY_BOLD).grid(row=0, column=1, sticky="w", padx=(16, 0))
        self.players = ttk.Treeview(lists, columns=("username", "balance", "status"), show="headings")
        for key, text, w in (("username", "Username", 120), ("balance", "Balance", 80), ("status", "Status", 80)):
            self.players.heading(key, text=text)
            self.players.column(key, width=w, anchor="center")
        self.players.grid(row=1, column=0, sticky="nsew")
        self.players.bind("<<TreeviewSelect>>", self._pick)
        self.log = ttk.Treeview(lists, columns=("at", "admin", "target", "action", "details"), show="headings")
        for key, text, w in (("at", "Time", 130), ("admin", "Admin", 80), ("target", "Player", 90),
                             ("action", "Action", 100), ("details", "Details", 160)):
            self.log.heading(key, text=text)
            self.log.column(key, width=w, anchor="center")
        self.log.grid(row=1, column=1, sticky="nsew", padx=(16, 0))
        self.selected = None

    def on_show(self, message=""):
        self.selected = None
        self.search_entry.delete(0, "end")
        self.balance_entry.delete(0, "end")
        self.info.configure(text="Search for a player to view their account.")
        self._say(message, theme.ERROR)
        self._refresh()
        self.search_entry.focus_set()

    def _say(self, text, color=theme.SUCCESS):
        self.message.configure(text=text, fg=color)

    def _refresh(self):
        self.unlock_btn.configure(state="normal" if self.selected and self.selected.isLocked else "disabled")
        self.set_btn.configure(state="normal" if self.selected else "disabled")
        self.players.delete(*self.players.get_children())
        for p in self.app.db.listPlayers():
            self.players.insert("", "end", values=(p["username"], f"{p['balance']:,}",
                                                   "Locked" if p["is_locked"] else "Active"))
        self.log.delete(*self.log.get_children())
        for r in self.app.db.getAdminLog(50):
            when = datetime.fromisoformat(r["at"]).astimezone().strftime("%m/%d %I:%M %p")
            self.log.insert("", "end", values=(when, r["admin"], r["target"], r["action"], r["details"]))
        if self.selected:
            p = self.selected
            self.info.configure(text=f"{p.username}   •   Status: {'Locked' if p.isLocked else 'Active'}"
                                     f"   •   Failed attempts: {p.failedAttempts}"
                                     f"   •   Balance: {p.getBalance():,}")

    def _pick(self, _event):
        sel = self.players.selection()
        if sel:
            username = self.players.item(sel[0], "values")[0]
            self.search_entry.delete(0, "end")
            self.search_entry.insert(0, username)
            self.search()

    def search(self):
        username = self.search_entry.get().strip()
        if not username:
            self._say("Enter a username.", theme.ERROR)
            return
        self.selected = self.app.user.searchPlayer(username)
        if self.selected is None:
            self.info.configure(text="")
            self._say("Player not found.", theme.ERROR)
        else:
            self._say("")
        self._refresh()

    def unlock(self):
        if self.selected:
            self.app.user.unlockAccount(self.selected)
            self._say(f"{self.selected.username} unlocked.")
            self._refresh()

    def set_balance(self):
        if not self.selected:
            return
        if self.app.user.resetBalance(self.selected, self.balance_entry.get()):
            self._say(f"{self.selected.username}'s balance set to {self.selected.getBalance():,}.")
            self.balance_entry.delete(0, "end")
        else:
            self._say("Invalid balance. Enter a whole number 0 or greater.", theme.ERROR)
        self._refresh()
