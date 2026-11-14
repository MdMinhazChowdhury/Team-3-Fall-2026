"""NFR3 benchmark: time every Game call over many random rounds and print a summary table.

    python benchmarks/nfr3_performance.py
    python benchmarks/nfr3_performance.py --rounds 20000
"""
import argparse
import platform
import random
import statistics
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tests")]

from blackjack import GameFactory                                  # noqa: E402
from blackjack.game import PLAYER_TURN                              # noqa: E402
from sqlite_db import SQLiteDatabase                                # noqa: E402
from stubs import DatabaseManagerStub, PlayerStub                   # noqa: E402


def run(db, rounds, seed):
    game = GameFactory().create_game(PlayerStub(chipBalance=10**12), db, deck_kwargs={"rng": random.Random(seed)})
    rng = random.Random(seed + 1)
    bet_times, action_times, final_times = [], [], []
    start_all = time.perf_counter()
    for _ in range(rounds):
        t = time.perf_counter()
        game.startRound(rng.choice([10, 25, 50, 100]))
        bet_times.append(time.perf_counter() - t)
        while game.state == PLAYER_TURN:
            t = time.perf_counter()
            game.playerAction(rng.choice(game.availableActions()))
            elapsed = time.perf_counter() - t
            (action_times if game.state == PLAYER_TURN else final_times).append(elapsed)
    return bet_times, action_times, final_times, time.perf_counter() - start_all


def row(name, values):
    ms = sorted(v * 1000 for v in values)
    p = lambda q: ms[min(len(ms) - 1, int(len(ms) * q))]
    return f"| {name} | {len(ms):,} | {statistics.mean(ms):.3f} | {p(0.95):.3f} | {p(0.99):.3f} | {ms[-1]:.3f} |"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rounds", type=int, default=10_000)
    args = ap.parse_args()
    print(f"Python {platform.python_version()} on {platform.system()} {platform.machine()}, "
          f"{args.rounds:,} rounds per database. Times in milliseconds. NFR3 limit: 1,000 ms.\n")
    print("| Call | Calls | Mean | 95th pct | 99th pct | Max |")
    print("|---|---|---|---|---|---|")
    with tempfile.TemporaryDirectory() as tmp:
        for label, db in (("stub DB", DatabaseManagerStub()), ("SQLite file", SQLiteDatabase(Path(tmp) / "b.db"))):
            bets, actions, finals, total = run(db, args.rounds, seed=100)
            print(row(f"startRound ({label})", bets))
            print(row(f"mid-round action ({label})", actions))
            print(row(f"last action + dealer + results + save ({label})", finals))
            print(f"| Total for {args.rounds:,} rounds ({label}) | | {total:.2f} s | | | |")
            if hasattr(db, "close"):
                db.close()


if __name__ == "__main__":
    main()
