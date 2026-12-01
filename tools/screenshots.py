"""Drives the GUI through every screen and saves screenshots to docs/screenshots/.

Needs a display. On Linux without one:  xvfb-run -s "-screen 0 1000x720x24" python tools/screenshots.py
Uses a throwaway database and a stacked deck so the hands shown are the same every run.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from blackjack import DatabaseManager, GameFactory, User  # noqa: E402
from blackjack.accounts import ADMIN  # noqa: E402
from blackjack_gui.app import App  # noqa: E402

OUT = ROOT / "docs" / "screenshots"

# Deal order: player, dealer up, player, dealer hole, then later draws.
DECK = ("10H 9S 6D 7C 5S "        # round 1: 16 vs 9+7, hit 5 -> 21; dealer 16 hits 8 -> bust
        "8C "
        "8H 10D 8S 7H 3C 10S 10C "  # round 2: split 8s: 8+3 -> double 10 = 21; 8+10 stand; dealer 17
        "AS KD QH 9C "              # round 3: blackjack
        "KH 5D 9H 10S")             # round 4: 19 in play (left mid-round for the screenshot)


def shot(app, name):
    app.update()
    app.after(150)
    app.update()
    OUT.mkdir(parents=True, exist_ok=True)
    subprocess.run(["import", "-window", str(app.winfo_id()), str(OUT / f"{name}.png")], check=True)
    print("saved", name)


def main():
    tmp = tempfile.mkdtemp()
    db = DatabaseManager(Path(tmp) / "demo.db")
    User.register(db, "admin", "adminpass1", role=ADMIN)
    factory = GameFactory()
    app = App(db, game_options={"deck_type": "stacked", "deck_kwargs": {"cards": factory.create_cards(DECK)},
                                "reshuffle_threshold": 0})
    app.geometry("1000x720+0+0")
    shot(app, "01_start")

    reg = app.show("register")
    reg.fields["username"].insert(0, "tyler")
    reg.fields["password"].insert(0, "short")
    reg.fields["confirm"].insert(0, "short")
    reg.submit()
    shot(app, "02_register_validation")
    for e, v in zip(reg.fields.values(), ("tyler", "blackjack1", "blackjack1")):
        e.delete(0, "end")
        e.insert(0, v)
    reg.submit()
    shot(app, "03_main_menu")

    table = app.show("table")
    shot(app, "04_betting")
    for v in (25, 50, 25):
        table.add_chip(v)
    table.deal()
    shot(app, "05_player_turn")
    table.act("hit")
    shot(app, "06_round_result")

    table.clear_bet()
    table.add_chip(50)
    table.deal()
    table.act("split")
    shot(app, "07_split")
    table.act("double")
    table.act("stand")
    shot(app, "08_split_result")

    table.clear_bet()
    table.add_chip(100)
    table.deal()
    shot(app, "09_blackjack")

    table.clear_bet()
    for _ in range(30):
        table.add_chip(100)
    shot(app, "10_insufficient_chips")

    table.clear_bet()
    app.show("menu")
    app.show("stats")
    shot(app, "11_stats")
    app.show("history")
    shot(app, "12_history")
    settings = app.show("settings")
    settings.card_back.set("Red")
    settings.table_color.set("Blue")
    settings.preview()
    settings.save()
    shot(app, "13_settings")
    app.show("rules")
    shot(app, "14_rules")
    table = app.show("table")
    table.add_chip(25)
    table.deal()
    shot(app, "15_custom_table")
    table.act("stand")

    app.logout()
    login = app.show("login")
    for _ in range(5):
        login.username.insert(0, "tyler")
        login.password.insert(0, "wrongpass")
        login.submit()
        login.username.delete(0, "end")
    shot(app, "16_account_locked")

    login.username.insert(0, "admin")
    login.password.insert(0, "adminpass1")
    login.submit()
    admin = app.screens["admin"]
    admin.search_entry.insert(0, "tyler")
    admin.search()
    shot(app, "17_admin_locked_player")
    admin.unlock()
    admin.balance_entry.insert(0, "2000")
    admin.set_balance()
    shot(app, "18_admin_after_changes")
    app.close()


if __name__ == "__main__":
    main()
