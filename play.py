"""Start the Blackjack Simulator.

    python play.py                       # play (database: ~/.blackjack_simulator/blackjack.db)
    python play.py --db demo.db          # use another database file
    python play.py --create-admin NAME   # create an admin account
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from blackjack_gui.__main__ import main  # noqa: E402

if __name__ == "__main__":
    main()
