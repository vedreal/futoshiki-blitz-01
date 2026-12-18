# Futoshiki Blitz: Fastest Inequality Grid Solver

[![make.fun](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/vedreal/futoshiki-blitz-01/rank.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/leaderboard)
[![reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/vedreal/futoshiki-blitz-01/reward.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)

Exact, fast Futoshiki solver in pure Python (standard library only).
Reads a batch of puzzles from `/input/<id>.in` and writes the solved
grids to `/output/<id>.out`; when no `/input` file is present it reads
stdin and writes stdout, so the public sample works by hand:

```text
1
4 6
0 0 0 0
3 0 0 0
4 0 0 0
0 0 0 0
0 0 0 1
0 1 0 2
0 2 0 3
1 2 1 3
2 3 2 2
3 1 3 0
```

Output:

```text
1 2 3 4
3 4 1 2
4 3 2 1
2 1 4 3
```

## How it works

- Each cell's domain is a bitmask of candidate values; initial domains
  exclude row/column givens directly.
- A work queue drives arc consistency: a singleton value is removed
  from its row/column peers, and each inequality `a < b` trims `a`
  below `b`'s maximum and `b` above `a`'s minimum, so bounds propagate
  through empty cells.
- After the queue drains, only rows/columns whose cells changed are
  scanned for hidden singles and naked pairs; deductions re-enter
  the queue.
- Branching is minimum-remaining-values, ties broken by inequality
  degree, values ascending, domains copied per branch.

Most minimal-clue puzzles are finished by propagation alone; the rest
need only a handful of guesses. See `NOTES.md` for measurements.
