"""GUI tests: visual/display, client-side validation, usability, GUI-backend integration - Phase 3.

Skipped when Tkinter or a display isn't available. On Linux without a screen:
    xvfb-run -a python -m pytest tests/gui
"""
import time

import pytest

tk = pytest.importorskip("tkinter")

from blackjack import DatabaseManager, GameFactory, User  # noqa: E402
from blackjack.accounts import ADMIN  # noqa: E402

try:
    _probe = tk.Tk()
    _probe.destroy()
except tk.TclError:
    pytest.skip("no display", allow_module_level=True)

from blackjack_gui.app import App  # noqa: E402

pytestmark = pytest.mark.gui

WIN_DECK = "10H 9S 6D 7C 5S 8C"          # 16 vs 16, hit 5 -> 21, dealer draws 8 -> bust
SPLIT_DECK = "8H 10D 8S 7H 3C 10S 10C"   # pair of 8s


@pytest.fixture
def make_app(tmp_path):
    apps = []

    def _make(deck=None):
        db = DatabaseManager(tmp_path / "gui.db")
        opts = {}
        if deck:
            f = GameFactory()
            opts = {"deck_type": "stacked", "deck_kwargs": {"cards": f.create_cards(deck)}, "reshuffle_threshold": 0}
        app = App(db, game_options=opts)
        app.update()
        apps.append(app)
        return app
    yield _make
    for app in apps:
        try:
            app.close()
        except tk.TclError:
            pass


def register(app, username="tyler", password="blackjack1", confirm=None):
    reg = app.show("register")
    for key, value in (("username", username), ("password", password), ("confirm", confirm or password)):
        reg.fields[key].insert(0, value)
    reg.submit()
    app.update()
    return reg


def login(app, username, password):
    scr = app.show("login")
    scr.username.insert(0, username)
    scr.password.insert(0, password)
    scr.submit()
    app.update()
    return scr


def canvas_text(screen):
    c = screen.canvas
    return " ".join(c.itemcget(i, "text") for i in c.find_all() if c.type(i) == "text")


# ---------- client-side validation ----------
@pytest.mark.rainy
@pytest.mark.parametrize("username,password,confirm,expected", [
    ("", "", "", "Fill in every field."),
    ("tyler", "blackjack1", "blackjack2", "Passwords don't match."),
    ("tyler", "short", "short", "Password must be at least 8 characters."),
    ("t y", "blackjack1", "blackjack1", "Username must be 3-20 letters, numbers, or underscores."),
])
def test_GU01_register_form_blocks_bad_input(make_app, username, password, confirm, expected):
    """GU-01: register form shows the error and creates nothing."""
    app = make_app()
    reg = app.show("register")
    for key, value in (("username", username), ("password", password), ("confirm", confirm)):
        reg.fields[key].insert(0, value)
    reg.submit()
    assert reg.error.cget("text") == expected
    assert app.db.listPlayers() == [] and app.user is None


@pytest.mark.rainy
def test_GU02_login_form_empty_and_wrong_password(make_app):
    """GU-02: empty fields are caught before the database; a wrong password shows the generic
    error and the password box is cleared."""
    app = make_app()
    User.register(app.db, "tyler", "blackjack1")
    scr = app.show("login")
    scr.submit()
    assert scr.error.cget("text") == "Enter your username and password."
    scr = login(app, "tyler", "wrongpass")
    assert scr.error.cget("text") == "Invalid username or password."
    assert scr.password.get() == "" and app.user is None


@pytest.mark.security
@pytest.mark.sunny
def test_GU03_password_fields_are_masked(make_app):
    """GU-03 (NFR4): every password entry hides what is typed."""
    app = make_app()
    assert app.screens["login"].password.cget("show")
    assert app.screens["register"].fields["password"].cget("show")
    assert app.screens["register"].fields["confirm"].cget("show")


# ---------- navigation / display of backend data ----------
@pytest.mark.sunny
def test_GU04_register_goes_straight_to_menu_with_balance(make_app):
    """GU-04: new account -> main menu showing the balance from the database."""
    app = make_app()
    register(app)
    menu = app.screens["menu"]
    assert app.current is menu and app.user.username == "tyler"
    assert menu.balance.cget("text") == "Balance: 1,000 chips"
    labels = [b.cget("text") for b in menu.buttons.winfo_children()]
    assert labels == ["Play", "Stats", "Settings", "Rules", "Logout"]


@pytest.mark.security
@pytest.mark.rainy
def test_GU05_screens_need_login(make_app):
    """GU-05: opening a logged-in screen without a session goes back to the start screen."""
    app = make_app()
    for name in ("menu", "table", "stats", "history", "settings", "admin"):
        assert app.show(name) is app.screens["start"]


@pytest.mark.security
@pytest.mark.rainy
def test_GU06_non_admin_denied_admin_panel_and_logged(make_app):
    """GU-06: a player who tries to open the admin panel is denied and the attempt is logged."""
    app = make_app()
    register(app)
    assert app.show("admin") is app.screens["menu"]
    assert app.screens["menu"].message.cget("text") == "Access denied."
    assert app.db.getAdminLog()[0]["action"] == "denied"


@pytest.mark.sunny
def test_GU07_rules_reachable_without_login(make_app):
    """GU-07 (NFR2, FR1): rules screen opens from the start screen and shows card values."""
    app = make_app()
    rules = app.show("rules")
    assert "Card values" in rules.text.get("1.0", "end")


# ---------- betting and table ----------
@pytest.mark.sunny
def test_GU08_chips_build_bet_and_clear(make_app):
    """GU-08: 25 + 50 + 100 shows Bet: 175; Clear resets to 0."""
    app = make_app()
    register(app)
    table = app.show("table")
    for b in table.chip_btns:
        b.invoke()
    assert table.bet_lbl.cget("text") == "Bet: 175"
    table.clear_btn.invoke()
    assert table.bet_lbl.cget("text") == "Bet: 0"


@pytest.mark.rainy
def test_GU09_bet_over_balance_blocked(make_app):
    """GU-09 (FR2): chips can't push the bet past the balance; 'Insufficient chips' is shown."""
    app = make_app()
    register(app)
    table = app.show("table")
    for _ in range(11):
        table.add_chip(100)
    assert table.pending_bet == 1000
    assert "Insufficient chips" in table.message


@pytest.mark.rainy
def test_GU10_bet_with_no_chips(make_app):
    """GU-10: pressing Bet with an empty bet shows a message and starts nothing."""
    app = make_app()
    register(app)
    table = app.show("table")
    table.deal_btn.invoke()
    assert app.game.state == "betting" and "Add chips" in table.message


@pytest.mark.sunny
def test_GU11_full_round_updates_screen_and_database(make_app):
    """GU-11: integration - bet 100, hit, win. Screen shows the result, balance 1,100, and the
    database has the hand and the new balance."""
    app = make_app(WIN_DECK)
    register(app)
    table = app.show("table")
    table.add_chip(100)
    table.deal_btn.invoke()
    assert "Dealer: 9 + ?" in canvas_text(table)
    table.action_btns["hit"].invoke()
    app.update()
    assert table.balance_lbl.cget("text") == "Balance: 1,100"
    assert "WIN (+100)" in canvas_text(table)
    assert app.db.getUser("tyler").getBalance() == 1100
    assert app.db.getHandHistory(app.user)[0]["outcome"] == "win"


@pytest.mark.sunny
def test_GU12_buttons_match_legal_actions(make_app):
    """GU-12 (FR7): action buttons are enabled exactly when Game allows the action."""
    app = make_app(SPLIT_DECK)
    register(app)
    table = app.show("table")
    for b in table.action_btns.values():
        assert b.cget("state") == "disabled"            # no round yet
    table.add_chip(50)
    table.deal()
    enabled = {a for a, b in table.action_btns.items() if b.cget("state") == "normal"}
    assert enabled == set(app.game.availableActions()) == {"hit", "stand", "double", "split"}
    table.act("split")
    table.act("hit")                                    # 8+3+10 = 21 -> hand 1 done
    enabled = {a for a, b in table.action_btns.items() if b.cget("state") == "normal"}
    assert enabled == set(app.game.availableActions())
    assert "split" not in enabled


@pytest.mark.rainy
def test_GU13_betting_locked_during_round_and_menu_blocked(make_app):
    """GU-13: chips/Bet are disabled mid-round and leaving the table is blocked."""
    app = make_app(SPLIT_DECK)
    register(app)
    table = app.show("table")
    table.add_chip(50)
    table.deal()
    assert all(b.cget("state") == "disabled" for b in table.chip_btns + [table.deal_btn, table.menu_btn])
    table.to_menu()
    assert app.current is table and "Finish the hand" in table.message


@pytest.mark.sunny
def test_GU14_keyboard_plays_a_round(make_app):
    """GU-14 (NFR8): a whole round with only the keyboard: 3 (100), Enter, H."""
    app = make_app(WIN_DECK)
    register(app)
    table = app.show("table")
    table.canvas.focus_set()
    for key in ("3", "Return", "h"):
        table.canvas.event_generate(f"<KeyPress-{key}>", keysym=key)
        app.update()
    assert app.game.state == "round_over" and app.user.getBalance() == 1100


@pytest.mark.performance
@pytest.mark.boundary
def test_GU15_result_displayed_within_one_second(make_app):
    """GU-15 (NFR3): from the last action to the result on screen (dealer turn, payout, save,
    redraw) takes under 1 second."""
    app = make_app(WIN_DECK)
    register(app)
    table = app.show("table")
    table.add_chip(100)
    table.deal()
    start = time.perf_counter()
    table.act("hit")
    app.update_idletasks()
    assert time.perf_counter() - start < 1.0
    assert "WIN" in canvas_text(table)


@pytest.mark.boundary
def test_GU16_out_of_chips_cannot_open_table(make_app):
    """GU-16: with 0 chips, Play shows the 'out of chips' message instead of the table."""
    app = make_app()
    register(app)
    app.user.chipBalance = 0
    menu = app.show("menu")
    menu.play()
    assert app.current is menu and "out of chips" in menu.message.cget("text")


# ---------- stats, history, settings ----------
@pytest.mark.boundary
def test_GU17_stats_empty_state(make_app):
    """GU-17: a new player sees 'No games played yet.' and a dash for win rate."""
    app = make_app()
    register(app)
    stats = app.show("stats")
    assert stats.empty.cget("text") == "No games played yet."
    assert stats.values["winRate"].cget("text") == "—"


@pytest.mark.sunny
def test_GU18_stats_and_history_show_saved_hands(make_app):
    """GU-18: after a round the stats and history screens show the database values."""
    app = make_app(WIN_DECK)
    register(app)
    table = app.show("table")
    table.add_chip(100)
    table.deal()
    table.act("hit")
    stats = app.show("stats")
    assert stats.values["handsPlayed"].cget("text") == "1"
    assert stats.values["winRate"].cget("text") == "100.0%"
    assert stats.values["netChips"].cget("text") == "+100"
    history = app.show("history")
    (row,) = history.tree.get_children()
    values = history.tree.item(row, "values")
    assert values[1] == "100" and values[5] == "Win" and values[6] == "+100"
    assert "♥" in values[2]                          # suit symbols shown


@pytest.mark.sunny
def test_GU19_settings_saved_and_applied_at_next_login(make_app):
    """GU-19 (NFR1): table color and card back persist across logout/login and recolor screens."""
    app = make_app()
    register(app)
    settings = app.show("settings")
    settings.card_back.set("Red")
    settings.table_color.set("Burgundy")
    settings.save_btn.invoke()
    app.logout()
    login(app, "tyler", "blackjack1")
    assert app.user.settings == {"card_back": "Red", "table_color": "Burgundy"}
    menu = app.screens["menu"]
    assert menu.cget("bg") == "#5c1426"


# ---------- admin ----------
@pytest.mark.sunny
def test_GU20_admin_unlocks_and_resets_balance(make_app):
    """GU-20: locked player -> admin searches, unlocks, sets balance; player can log in again."""
    app = make_app()
    User.register(app.db, "tyler", "blackjack1")
    User.register(app.db, "boss", "adminpass1", role=ADMIN)
    for _ in range(5):
        login(app, "tyler", "nope-nope")
    assert "locked" in app.screens["login"].error.cget("text")
    login(app, "boss", "adminpass1")
    admin = app.screens["admin"]
    assert app.current is admin
    admin.search_entry.insert(0, "tyler")
    admin.search()
    assert "Status: Locked" in admin.info.cget("text")
    admin.unlock_btn.invoke()
    admin.balance_entry.insert(0, "5000")
    admin.set_btn.invoke()
    assert len(admin.log.get_children()) == 2
    app.logout()
    login(app, "tyler", "blackjack1")
    assert app.user.getBalance() == 5000


@pytest.mark.rainy
def test_GU21_admin_bad_input(make_app):
    """GU-21: unknown player and invalid balance show errors and change nothing."""
    app = make_app()
    User.register(app.db, "tyler", "blackjack1")
    User.register(app.db, "boss", "adminpass1", role=ADMIN)
    login(app, "boss", "adminpass1")
    admin = app.screens["admin"]
    admin.search_entry.insert(0, "ghost")
    admin.search()
    assert admin.message.cget("text") == "Player not found."
    admin.search_entry.delete(0, "end")
    admin.search_entry.insert(0, "tyler")
    admin.search()
    admin.balance_entry.insert(0, "-20")
    admin.set_balance()
    assert admin.message.cget("text").startswith("Invalid balance")
    assert app.db.getUser("tyler").getBalance() == 1000
