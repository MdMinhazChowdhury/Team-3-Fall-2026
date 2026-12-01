"""python -m blackjack_gui [--db PATH] [--create-admin USERNAME]"""
import argparse
import getpass
import sys

from blackjack import DatabaseManager, User
from blackjack.accounts import ADMIN
from blackjack.database import default_db_path


def main(argv=None):
    ap = argparse.ArgumentParser(description="Blackjack Simulator")
    ap.add_argument("--db", default=str(default_db_path()),
                    help="SQLite database file (default: %(default)s)")
    ap.add_argument("--create-admin", metavar="USERNAME",
                    help="create an admin account (prompts for the password) and exit")
    args = ap.parse_args(argv)
    db = DatabaseManager(args.db)

    if args.create_admin:
        password = getpass.getpass("Admin password: ")
        if password != getpass.getpass("Confirm password: "):
            db.close()
            sys.exit("Passwords don't match.")
        user, error = User.register(db, args.create_admin, password, role=ADMIN)
        db.close()
        if user is None:
            sys.exit(error)
        print(f"Admin '{args.create_admin}' created in {args.db}")
        return

    try:
        from .app import App
    except ImportError as exc:      # Linux without the Tk package
        db.close()
        sys.exit(f"Tkinter is not available ({exc}). On Debian/Ubuntu: sudo apt install python3-tk")
    App(db).mainloop()


if __name__ == "__main__":
    main()
