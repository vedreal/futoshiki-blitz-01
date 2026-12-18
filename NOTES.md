# Notes

## Design

Bitmask domains, queue-driven arc consistency (singleton elimination in
row/column; inequality bound trimming through empty cells), hidden
singles + naked pairs scanned only in dirty units, MRV branching with
inequality-degree tie-break, ascending values, domain list copied per
branch. Initial domains exclude row/column givens directly so given
singletons never enter the peer-removal queue.

## Experiments (node / propagation / unit-scan counts, deterministic)

Variants were compared on the 31-puzzle practice file plus 122
self-generated minimal-clue puzzles (random Latin square, neighbour
inequalities + givens added until unique, then every clue removal
tested so no clue can be dropped; sizes 4-8, mixed inequality/given
densities including 8x8 with many inequalities and few givens, and
8x8 with no inequalities).

- Queue propagation + MRV only (no hidden singles): 1840 search nodes
  on practice+edges. Adding hidden singles: 140. This is the big win.
- Naked pairs on top: ~11% fewer nodes again (319 vs 380 on the first
  82 generated puzzles), integrated into the same dirty-unit scan.
- MRV tie-break by inequality degree: consistently fewer nodes
  (e.g. 122 -> 106 on a held-out 40-puzzle set); dynamic-degree and
  least/most-constraining value orders helped on one set and hurt on
  another, so ascending values were kept.
- An incremental position-mask design (hidden singles detected on
  every domain shrink, no unit scans) matched node counts but was
  slower in wall time: per-shrink bookkeeping cost more than the
  dirty-unit scans it saved. Rejected.
- Direct initial domains (exclude row/column givens up front) cut
  practice+generated wall time ~18% versus queueing every given.

## Verification

- Kit examples ex1-brief, ex2-edges, p1-practice: byte-identical to
  the reference outputs, via stdin and via simulated /input -> /output.
- Fuzz: 200 random 4x4 puzzles checked against an independent
  solution counter (147 unique-solution cases matched exactly);
  200 random puzzles of sizes 4-8 verified against all rules
  (Latin rows/columns, givens, inequalities).
- All 122 generated minimal-clue puzzles solved to their exact
  generating Latin square.
- Practice file (31 puzzles): ~13 ms in-process best-of-30 on the
  build machine (shared CPU, so treat as indicative); most puzzles
  finish by propagation alone, the hardest practice puzzle needs
  36 search nodes.
