# LIFELINE — Algorithmic Relief-Command Engine

A decision-support engine for a disaster-relief command. Six operational decisions are modelled as computational problems, solved with from-scratch algorithms, and combined in a seven-day relief campaign played on a 50-case synthetic dataset (seed 24, version `iter1-seed24-v1`).

Repository: see `repository.txt`.

## Setup and run

Python 3.10+ is required.

```bash
python -m pip install -r requirements.txt
python run.py all        # everything in sequence, about 4 minutes
```

`python run.py all` runs: dataset load with checksum, static run on 50 cases, seven-day campaign, experiments, plots and the 72 tests.

Single steps: `python run.py static | campaign | experiments | plots | tests`.
Options: `--cases 24-47 24-48` (campaign cases), `--rounds 1 2` (experiment rounds), `--data path/to/cases.xlsx`.
Tests only: `python -m pytest tests`.

## Project layout

```
README.md            this file: setup, problems, recommendation, limitations
prediction_log.md    predictions made before each experiment round, with outcomes
report.pdf / .docx   final project report
repository.txt       GitHub link
members.txt          members
run.py               single entry point
data/                cases.xlsx and its SHA-256
src/                 loader, validation, modules mod_a..mod_i, campaign, invariants, pool, static_run, experiments, plots
tests/               test_modules (unit), test_campaign (integration), test_reference, test_faults (fault injection)
results/             results.csv, growth_fits.csv, comparison_tables.csv, campaign_results.csv,
                     static_run.csv, plots/, sample_outputs/, test_report.txt, run_output.txt
```

## Problem definitions

Notation: n elements, W capacity, V locations, E roads, m pattern length. Step cost u→v is minutes + penalty of v.

| Module | Input → output (objective) | Primary | Baseline |
|---|---|---|---|
| A Inventory | n crates, W → loadable set of maximum value | 0/1 knapsack DP, O(nW) | ratio greedy O(n log n); exhaustive O(2^n) as reference |
| B Routes | graph, source, blocked roads → cheapest route, reachable set, fewest-roads route | Dijkstra with binary heap, O((V+E) log V) | BFS, O(V+E) |
| C Windows | n windows → max count or max value, touching allowed | earliest-finish greedy O(n log n); weighted DP O(n log n) | earliest-start greedy; exhaustive O(2^n) |
| D Queue | n alarms → one release per tick, urgency order | binary heap O(n log n) | insertion list O(n²); FIFO in campaign |
| E Radio | log, phrase, reports → all starts, edit distance and script, prefix-free code | KMP O(n+m); DP O(nm); Huffman O(k log k) | naive search O(nm) |
| F Cable | reachable roads → minimum spanning set | Kruskal O(E log E) | Prim with heap |
| G Chains, drum | dims, prices → bracketing and cutting plan | DP O(n³), O(L²) | exhaustive |
| H Hard | rules, rations, sites, sensor graph → assignment, subset, tour, cover | backtracking / branch and bound / bounded search | exhaustive |
| I Sites, numbers | n sites, two numbers → closest pair, product | divide and conquer O(n log n); Karatsuba | brute force; grade school |

Orders are total: ties break by id. Ratios use cross-multiplication. Invalid or infeasible inputs return explicit statuses (`FAIL`, `TRIP_SKIPPED`, `None`), never a made-up answer.

## Changes from the proposal

| Module | Proposal | Final | Reason |
|---|---|---|---|
| A | exhaustive primary | knapsack DP primary; exhaustive kept as reference for n ≤ 22 | 2^n is infeasible on large cases |
| C | greedy / exhaustive | greedy for count, weighted DP for value, earliest-start baseline | exhaustive cannot run beyond ~20 windows |
| D | heap / insertion | retained; FIFO added in the campaign | insertion list returns the same order |
| E | KMP, Huffman | retained; edit-distance DP added | module contract |
| H | backtracking / exhaustive | retained; failed-state memo (rations), leaf rule (cover), nearest-neighbour + 2-opt for tours above 11 sites (flagged inexact) | plain search exceeds limits on large cases |
| B, F, G, I | as proposed | retained | — |

## Operation counts

Ordering/queues: comparisons plus moves (swap = 2). Search: character comparisons. Routes: edges examined plus queue operations. Cable: edges examined, find steps, unions (Prim: edges plus heap operations). Tabulation: table cells computed (matrix chain counts cells, not inner split steps). Hard problems: search nodes, assignments or subsets evaluated.

## Libraries and measurement

`openpyxl` (loading), `numpy`/`scipy` (percentiles, regression), `matplotlib` (plots), `pytest`. No library routine performs a core algorithm; Python's `sorted` only orders inputs (Kruskal edges, alarm stream, crate ratios). Timing: one discarded warm-up, median and IQR of 5 runs, single thread, loading excluded; memory is the `tracemalloc` peak of one extra run. Hardware: 2 vCPU Linux container, CPython 3. The per-run DNF limit is 10 s (statement: 300 s); no run reached it.

## Recommendation

| Module | Ship | Evidence | Depends on | Wrong when → measure |
|---|---|---|---|---|
| A | knapsack DP | A2: exact, about 0.8 s at n=1600; greedy lost 80 of 180 value on case 24-47 | W in the thousands | W above ~10^6 → table cells above 10^8 |
| B | Dijkstra | B2; case 24-48: BFS route costs 58 more | non-negative costs | negative or time-varying costs → any negative step in validation |
| C | EFT greedy (count), weighted DP (value) | C2: linear after sort; earliest-start picked 160 vs 478 windows | independent windows | shared resources → failed compatibility check |
| D | heap | D2: 7.6M vs 0.18M operations at n=4000 | growing backlog | list acceptable only if peak backlog < 50 |
| E | KMP, DP, Huffman | E1: 2n vs 40n comparisons | single pattern | many patterns → total pattern length above 10^4 |
| F | Kruskal | F1: about 3x faster than Prim | sparse graph | E/V above ~50 |
| G | DP | G1/G2: cubic and quadratic fits, R² > 0.99 | n up to hundreds | n above ~2000 → runtime above 5 min |
| H | backtracking / B&B / leaf rule | H1/H2 solve planted instances; tour exact up to 11 sites | planted structure | unplanted hard 3-SAT near ratio 4.3 → nodes above 10^6 |
| I | divide and conquer, Karatsuba | I1: 28x faster at n=2000; I2: Karatsuba ahead from about 128 digits | large n | n below ~128 → brute force is as good |

Top failure modes: (1) plans use one static map per day, so a mid-day closure makes route and cable plans stale; (2) tours above 11 sites are heuristic with no error bound; (3) exact DP memory grows with W and L.

## Known limitations

- Day modifiers apply to their own day only; the day-6 flood closure persists on day 7.
- Large tours use nearest-neighbour with 2-opt and are flagged inexact.
- Subset-sum memoisation is O(n·target) memory in the worst case.
- Long-number operands are truncated to 500 digits.
- Python timings carry interpreter overhead; ratios are more reliable than absolute times.
