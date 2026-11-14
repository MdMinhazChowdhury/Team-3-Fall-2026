Python 3.13.17 on Linux x86_64, 10,000 rounds per database. Times in milliseconds. NFR3 limit: 1,000 ms.

| Call | Calls | Mean | 95th pct | 99th pct | Max |
|---|---|---|---|---|---|
| startRound (stub DB) | 10,000 | 0.013 | 0.041 | 0.065 | 4.439 |
| mid-round action (stub DB) | 2,176 | 0.006 | 0.009 | 0.019 | 0.075 |
| last action + dealer + results + save (stub DB) | 9,084 | 0.019 | 0.029 | 0.055 | 2.149 |
| Total for 10,000 rounds (stub DB) | | 0.31 s | | | |
| startRound (SQLite file) | 10,000 | 0.173 | 1.528 | 2.075 | 9.075 |
| mid-round action (SQLite file) | 2,176 | 0.010 | 0.015 | 0.023 | 0.404 |
| last action + dealer + results + save (SQLite file) | 9,084 | 1.638 | 2.311 | 3.523 | 37.126 |
| Total for 10,000 rounds (SQLite file) | | 16.64 s | | | |
