"""Main window. Holds the database, the logged-in user, and that player's Game, and switches
between screens. All game rules live in the blackjack package (NFR10); the GUI only calls
Game, User/Player/Admin, and DatabaseManager."""
import tkinter as tk
from tkinter import ttk

from blackjack import GameFactory, Player

from . import theme
from .screens import (AdminScreen, HistoryScreen, LoginScreen, MainMenu, RegisterScreen, RulesScreen,
                      SettingsScreen, StartScreen, StatsScreen, TableScreen)

SCREENS = {
    "start": StartScreen, "login": LoginScreen, "register": RegisterScreen, "menu": MainMenu,
    "table": TableScreen, "stats": StatsScreen, "history": HistoryScreen, "settings": SettingsScreen,
    "rules": RulesScreen, "admin": AdminScreen,
}
PUBLIC = {"start", "login", "register", "rules"}
PLAYER_ONLY = {"table", "stats", "history", "settings"}


class App(tk.Tk):
    def __init__(self, db, game_options=None, factory=None):
        super().__init__()
        self.db = db
        self.factory = factory or GameFactory()
        self.game_options = game_options or {}
        self.user = None
        self.game = None
        self.current = None

        self.title("Blackjack Simulator")
        self.geometry("1000x720")
        self.minsize(900, 660)
        self.configure(bg=theme.TABLE_COLORS["Green"])
        self.option_add("*Font", theme.BODY)
        self._style_ttk()

        # Keyboard use (NFR8): Enter activates the focused button like Space does.
        self.bind_class("Button", "<Return>", lambda e: (e.widget.invoke(), "break")[1])
        self.bind("<KeyPress>", self._on_key)
        self.protocol("WM_DELETE_WINDOW", self.close)

        container = tk.Frame(self)
        container.pack(fill="both", expand=True)
        container.rowconfigure(0, weight=1)
        container.columnconfigure(0, weight=1)
        self.screens = {}
        for name, cls in SCREENS.items():
            screen = cls(container, self)
            screen.grid(row=0, column=0, sticky="nsew")
            self.screens[name] = screen
        self.show("start")

    def _style_ttk(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Treeview", font=theme.SMALL, rowheight=26, background="#ffffff",
                        fieldbackground="#ffffff", foreground="#111111")
        style.configure("Treeview.Heading", font=(theme.FAMILY, 11, "bold"))

    # ---------- navigation ----------
    def table_color(self) -> str:
        if isinstance(self.user, Player):
            return theme.TABLE_COLORS.get(self.user.settings["table_color"], theme.TABLE_COLORS["Green"])
        return theme.TABLE_COLORS["Green"]

    def show(self, name: str, message: str = ""):
        if name not in PUBLIC and self.user is None:
            name, message = "start", "Please log in first."
        elif name == "admin" and not self.user.isAdmin:
            # Non-admins are denied and the attempt is logged (Phase 1.2 admin use case).
            self.db.logAdminAction(self.user.username, "-", "denied", "Non-admin tried to open the admin panel")
            name, message = "menu", "Access denied."
        elif name in PLAYER_ONLY and not isinstance(self.user, Player):
            name = "menu"
        screen = self.screens[name]
        self.current = screen
        screen.recolor(self.table_color())
        screen.on_show(message)
        screen.tkraise()
        return screen

    # ---------- session ----------
    def start_session(self, user):
        self.user = user
        self.game = None
        if isinstance(user, Player):
            self.game = self.factory.create_game(user, self.db, **self.game_options)
        self.show("admin" if user.isAdmin else "menu")

    def logout(self):
        if self.user is not None:
            self.user.logout()
        self.user = None
        self.game = None
        self.show("start", "Logged out.")

    def _on_key(self, event):
        if self.current is not None:
            self.current.handle_key(event)

    def close(self):
        try:
            self.db.close()
        finally:
            self.destroy()
