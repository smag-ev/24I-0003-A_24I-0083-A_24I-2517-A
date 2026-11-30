# Prediction Log

Each entry follows the same order: the experiment, the expected winner, a numerical prediction with a tolerance, the reasoning, and, after the run, the measured value, a verdict (HIT when the measurement lies inside the stated tolerance, MISS otherwise) and what was wrong and why. Predictions are copied unchanged from the version written before any experiment ran (`results/prediction_log_pre_run.md`); only the Result, Verdict and Post-mortem lines were added afterwards.

| Round | Modules | Predictions written | Experiments run |
|---|---|---|---|
| 1 | A, C, D | 2026-11-27, 15:30 PKT | 2026-11-30 (final run) |
| 2 | B, F | 2026-11-27, 15:30 PKT | 2026-11-30 (final run) |
| 3 | E, I | 2026-11-27, 15:30 PKT | 2026-11-30 (final run) |
| 4 | G, H | 2026-11-27, 15:30 PKT | 2026-11-30 (final run) |

The predictions were written on 2026-11-27 for the 50-case Iteration 1 dataset. After the master release arrived, the experiments were run again on the group's own computer (Windows, Intel Core i7-9750H, 32 GB RAM, CPython 3, single thread, no per-run time limit) with inputs pooled from master_release_v1; the predictions were not changed, and the Result column and verdicts below use this final run. Measurement: median of 5 runs after one discarded warm-up. Earlier, after the first complete run on the 50-case dataset, experiment B2_full was added (see P7). Timings vary by a few percent between runs, so verdicts near a tolerance edge are marked as such in the post-mortem. Operation counts are deterministic.

---

## Round 1: Modules A, C, D (selection, scheduling, queue)

### P1. A1_small: exhaustive vs knapsack_dp vs greedy_ratio, n = 10..22

- **Expected winner:** knapsack_dp for n >= 14; greedy_ratio fastest at every size
- **Reasoning:** The recursion visits 2^n leaves at an assumed 1-2 microseconds each; the DP costs n*W cells; greedy is one sort.

| Prediction (tolerance) | Measured | Verdict |
|---|---|---|
| Exhaustive operations = 2^n exactly (tolerance 0) | 1,048,576 at n=20 and 4,194,304 at n=22 | HIT |
| Exhaustive time at n=20: 2 s (1 to 4 s) | 0.41 s | MISS |
| Exhaustive time at n=22: 8 s (4 to 14 s), no DNF | 1.61 s, no DNF | MISS |
| knapsack_dp beats exhaustive from n=14 | DP is faster at every size (0.08 ms vs 6.2 ms at n=14) | HIT |

- **What was wrong and why:** Operation counts are exact, but the cost per leaf was about 0.4 microseconds, three to five times below the assumed constant. Constants of CPython recursion were guessed rather than measured on a small run first.

### P2. A2_scale: knapsack_dp vs greedy_ratio, n = 100..1600, W = total weight / 4

- **Expected winner:** greedy_ratio on time; knapsack_dp on value
- **Reasoning:** DP work is n x W and W grows with n, so time grows quadratically; greedy is one sort. Large random inputs have many small crates, so the ratio rule should fill the truck almost completely.

| Prediction (tolerance) | Measured | Verdict |
|---|---|---|
| DP time slope 2.0 (±0.25) | 1.97 | HIT |
| Greedy time slope 1.1 (±0.2) | 1.02 | HIT |
| Greedy value / DP value at n=1600 >= 0.99 | 47,828 / 47,828 = 1.0 | HIT |
| DP median time at n=1600: 3 s (1 to 8 s) | 0.82 s | MISS |

- **What was wrong and why:** The shape was right and the constant was wrong: the DP row update is a list comprehension, which is faster than the per-cell loop assumed.

### P3. C1_small: exhaustive vs eft_greedy, n = 8..18

- **Expected winner:** eft_greedy at every size
- **Reasoning:** Exhaustive search over windows prunes incompatible branches, so the growth base should be between 1.3 and 2.0 per window.

| Prediction (tolerance) | Measured | Verdict |
|---|---|---|
| eft_greedy wins at every size | Yes (below 0.01 ms vs 48 ms for the exhaustive search at n=18) | HIT |
| Exhaustive time growth base 1.3 to 2.0 per window | 1.65 | HIT |

- **What was wrong and why:** No post-mortem needed (exhaustive search grows by a factor of 1.65 per window).

### P4. C2_scale: eft_greedy, earliest_start, weighted_dp, n = 250..4000

- **Expected winner:** eft_greedy (count); weighted_dp is the slowest
- **Reasoning:** All three are dominated by one sort; the weighted DP adds a binary search and a table. Earliest-start ignores finish times, so it should lose windows.

| Prediction (tolerance) | Measured | Verdict |
|---|---|---|
| Time slope 1.1 (±0.2) for eft_greedy and weighted_dp | 1.01 and 1.11 | HIT |
| earliest_start picks 10 to 40 percent fewer windows at n=4000 | 365 vs 608 windows, 40 percent fewer | HIT |
| weighted_dp is 3 to 8 times slower than eft_greedy | 6.9 times | HIT |

- **What was wrong and why:** The loss (40.0 percent) sits exactly at the upper edge of the tolerance: one long early window blocks many short ones.

### P5. D1_stream: heap_queue vs insertion_list on the pooled alarm stream

- **Expected winner:** tie (insertion_list as fast or faster)
- **Reasoning:** Alarms were assumed to arrive at about one per tick, so the backlog stays short and an insertion list never shifts far.

| Prediction (tolerance) | Measured | Verdict |
|---|---|---|
| Time ratio insertion/heap at n=4000 between 0.3 and 1.2 | 5.47 | MISS |

- **What was wrong and why:** The arrival rate of tiers M and L is 1.2 to 1.8 per tick (stated in the Iteration 1 approach note), so the backlog grows and the list becomes quadratic (slope 1.89). The data description was not checked before predicting.

### P6. D2_burst: heap_queue vs insertion_list, all alarms at tick 0, n = 250..4000

- **Expected winner:** heap_queue on operations and time
- **Reasoning:** Heap: about n log n operations. Insertion: about n^2/2 shifts and comparisons.

| Prediction (tolerance) | Measured | Verdict |
|---|---|---|
| Heap operations at n=4000: 250,000 (150,000 to 450,000) | 179,701 | HIT |
| Insertion operations at n=4000: 8 million (4 to 12 million) | 8,413,640 | HIT |
| Operation slopes: heap 1.15 (±0.1), insertion 2.0 (±0.1) | 1.16 and 2.02 | HIT |
| Time ratio insertion/heap at n=4000: 5 (2 to 12) | 37.1 | MISS |

- **What was wrong and why:** The Python heap was assumed to have a much larger constant than the simple insertion loop. In fact one insertion step (compare and shift on a long list) cost about as much as a heap step, so the time ratio followed the operation ratio of 47.

---

## Round 2: Modules B, F (graphs on synthetic connected graphs, E = 3V)

### P7. B1_scale: dijkstra vs bfs on synthetic graphs (E = 3V), V = 250..4000

- **Expected winner:** bfs on time; dijkstra on answer quality (cheapest cost)
- **Reasoning:** BFS examines 2E edges and V nodes; Dijkstra adds heap operations.

| Prediction (tolerance) | Measured | Verdict |
|---|---|---|
| BFS operations at V=4000: 28,000 (±10 percent) | 27,998 | HIT |
| Dijkstra operations at V=4000: 45,000 (±30 percent) | 23,450 | MISS |
| BFS time slope 1.0 (±0.15) | 1.19 | MISS |
| Dijkstra time slope 1.1 (±0.15) | 1.30, R² 0.48 | MISS |
| Dijkstra/BFS time ratio 3 (1.5 to 6) | 4.2 | HIT |

- **What was wrong and why:** The run stops at the target, so the work depends on how far the random target lies, not on V (R² 0.48). This was a flaw in the experiment design. Experiment B2_full (no target) was added after the first run: Dijkstra operations 35,944 at V=4000, slope 1.00, R² 0.998. The B1 predictions above are scored as made.

### P8. F1_scale: kruskal vs prim_heap, V = 250..4000

- **Expected winner:** kruskal
- **Reasoning:** Kruskal's sort runs in compiled code; Prim pays a Python heap push and pop per edge.

| Prediction (tolerance) | Measured | Verdict |
|---|---|---|
| Kruskal faster by 3 times (1.5 to 6) at V=4000 | 3.2 times | HIT |
| Kruskal operations 40,000 (±40 percent) | 76,434 | MISS |
| Prim operations 100,000 (±40 percent) | 693,886 | MISS |
| Time slope 1.1 (±0.15) for both | Kruskal 1.27, Prim 1.13 | MISS |

- **What was wrong and why:** Operation estimates counted only edges. The defined counts also include find steps and unions (Kruskal) and heap comparisons and moves (Prim), which is about 7 times more for Prim. Kruskal's time slope exceeds the tolerance by 0.02, which is within the noise of the smallest sizes.

---

## Round 3: Modules E, I (strings, geometry, long numbers)

### P9. E1_nearmiss: kmp vs naive_search, case 24-49 log, 40-symbol pattern, n = 3,000..48,000

- **Expected winner:** kmp
- **Reasoning:** The near-miss pattern matches 39 symbols at every start for the naive scan, while KMP never backs up in the text.

| Prediction (tolerance) | Measured | Verdict |
|---|---|---|
| KMP comparisons = 2n (±5 percent) | 96,038 = 2.0008 n | HIT |
| Naive comparisons about 39n (±10 percent) | 1,918,440 = 39.97 n | HIT |
| Operation ratio 19.5 (15 to 22) | 20.0 | HIT |
| Time ratio naive/KMP 8 (4 to 15) | 13.9 | HIT |
| Time slope 1.0 (±0.05) | KMP 1.09, naive 0.99 | MISS |

- **What was wrong and why:** Operation counts were exact. The time ratio (13.9) fell inside the tolerance near its upper end: the naive inner loop pays a Python index and compare for every character. The KMP slope of 1.09 is slightly above the band (probably noise at the smallest size, not analysed further).

### P10. E2_typical: kmp vs naive_search, pooled logs, 12-symbol pattern, n = 5,000..80,000

- **Expected winner:** naive_search by 1.0 to 1.6 times
- **Reasoning:** On ordinary text a mismatch usually occurs on the first character, so both scans cost about n comparisons and KMP only adds its table.

| Prediction (tolerance) | Measured | Verdict |
|---|---|---|
| Operation counts within 10 percent | 86,952 vs 89,201 (2.6 percent apart) | HIT |
| Naive faster by 1.0 to 1.6 times | KMP faster: 0.0073 s vs 0.0088 s | MISS |

- **What was wrong and why:** The direction was wrong: the naive loop restarts an inner while loop at every position, which costs more than KMP's single pass even when the comparison counts are equal.

### P11. E3_edit: edit_dp on random strings, n = 50..800

- **Expected winner:** (single algorithm)
- **Reasoning:** The table has n x n cells.

| Prediction (tolerance) | Measured | Verdict |
|---|---|---|
| Operation slope 2.00 (±0.02) | 2.00 | HIT |
| Time slope 2.0 (±0.15) | 2.10 | HIT |
| Time at n=800: 0.4 s (0.2 to 0.9 s) | 0.13 s | MISS |

- **What was wrong and why:** Cells cost less than assumed (about 0.2 microseconds each: 640,000 cells in 0.13 s).

### P12. E4_huffman: n = 5,000..80,000

- **Expected winner:** (single algorithm)
- **Reasoning:** Linear counting pass plus a heap over at most 38 symbols.

| Prediction (tolerance) | Measured | Verdict |
|---|---|---|
| Time slope 1.0 (±0.1) | 0.87 | MISS |
| Encoded length 5.1 bits per symbol (4.5 to 5.5) | 4.79 | HIT |

- **What was wrong and why:** The slope of 0.87 is slightly below the band; the counting pass has a fixed start-up cost that matters at the smallest size (not analysed further).

### P13. I1_closest: closest_dc vs brute_force, n = 125..2000

- **Expected winner:** closest_dc from n = 250 to 500
- **Reasoning:** Brute force costs n(n-1)/2 distance evaluations; divide and conquer costs about n log n.

| Prediction (tolerance) | Measured | Verdict |
|---|---|---|
| Brute-force operations n(n-1)/2 | 1,999,000 at n=2000 | HIT |
| closest_dc time slope 1.2 (±0.2) | 1.18 | HIT |
| closest_dc faster by 12 times (5 to 40) at n=2000 | 48 times | MISS |
| Crossover between n=125 and n=500 | D&C already faster at n=125 (0.39 ms vs 1.7 ms) | MISS |

- **What was wrong and why:** At n=125 the brute force already costs 7750 evaluations, so divide and conquer wins immediately. The crossover lies below the smallest measured size. The advantage at n=2000 (48 times) exceeded the upper tolerance of 40.

### P14. I2_mult: karatsuba vs grade_school, 64..2048 digits

- **Expected winner:** karatsuba from about 1024 digits
- **Reasoning:** Digit-list additions and subtractions cost more than the saved digit products at small sizes.

| Prediction (tolerance) | Measured | Verdict |
|---|---|---|
| Digit-multiplication slope: Karatsuba 1.55 (±0.15), grade school 2.00 | 1.58 and 2.00 | HIT |
| Time crossover between 512 and 2048 digits | Karatsuba ahead from 128 digits (at 64 digits it is about 7 percent slower) | MISS |
| Karatsuba faster by 1.3 times (0.8 to 2.5) at 2048 digits | 4.1 times | MISS |

- **What was wrong and why:** The overhead of the digit-list additions was overestimated; the cutoff of 16 digits keeps the base case cheap (not analysed further).

---

## Round 4: Modules G, H (dynamic programming and hard questions)

### P15. G1: mcm_dp (n = 16..256), mcm_dp vs mcm_exhaustive (n = 6..11)

- **Expected winner:** mcm_dp from n = 8
- **Reasoning:** n^2/2 cells, each with a split loop of average length n/3.

| Prediction (tolerance) | Measured | Verdict |
|---|---|---|
| Operation (cell) slope 2.00 (±0.02) | 2.021 | MISS |
| Time slope 2.8 (±0.3) | 2.91 | HIT |
| Time at n=256: 1.5 s (0.8 to 4 s) | 0.41 s | MISS |
| Exhaustive growth base about 3 (2.5 to 3.5) | 3.0 in time and in calls | HIT |
| mcm_dp faster from n=8 | faster at every size from n=6 (0.02 ms vs 0.8 ms at n=8) | HIT |

- **What was wrong and why:** The cell-slope missed the stated tolerance by 0.001. The absolute time was overestimated for the same reason as in P2.

### P16. G2: rod_dp (L = 50..800), rod_dp vs rod_exhaustive (L = 8..18)

- **Expected winner:** rod_dp
- **Reasoning:** L^2/2 cells; the plain recursion has exactly 2^L calls.

| Prediction (tolerance) | Measured | Verdict |
|---|---|---|
| Operation slope 2.00 (±0.02) | 1.99 | HIT |
| Time slope 2.0 (±0.15) | 2.04 | HIT |
| Exhaustive calls = 2^L | 262,144 at L=18 | HIT |

- **What was wrong and why:** No post-mortem needed.

### P17. H1: sat_backtracking vs sat_exhaustive on planted 3-SAT (3n clauses)

- **Expected winner:** sat_backtracking
- **Reasoning:** Unit propagation prunes most of the tree; exhaustive search finds the planted assignment at an unpredictable position.

| Prediction (tolerance) | Measured | Verdict |
|---|---|---|
| Backtracking solves n up to 320 with no DNF; nodes at n=320 below 5,000 (below 20,000) | 85 nodes | HIT |
| Exhaustive operations between 2^(n-4) and 2^n | 58,740 at n=20 (2^16 = 65,536) | MISS |
| Exhaustive semi-log fit poor (R² below 0.9) | R² 0.991 | MISS |

- **What was wrong and why:** The planted assignment happened to lie late in the binary order for every size, so the fit was clean. The statement about a poor fit was an expectation about randomness, and the sample did not show it.

### P18. H2: subset_backtracking vs subset_exhaustive (rations)

- **Expected winner:** subset_backtracking
- **Reasoning:** The planted target is found by the sorted search with the suffix bound; the failed-state memo bounds the rest.

| Prediction (tolerance) | Measured | Verdict |
|---|---|---|
| No DNF up to n=400 | None | HIT |
| Nodes at n=400 between 400 and 50,000 | 239 | MISS |
| Exhaustive operations between 2^(n-4) and 2^n | 8,023 at n=20 (2^16 = 65,536) | MISS |

- **What was wrong and why:** The descending order finds the planted half almost directly (about n/2 nodes). The exhaustive search found a solution earlier than 2^(n-4) probably because many subsets of 20 values sum to the target (not checked).

### P19. H3: tour_branch_bound vs tour_exhaustive, n = 5..10 sites

- **Expected winner:** tour_branch_bound from n = 7
- **Reasoning:** Branch and bound with the nearest-neighbour + 2-opt bound should visit a few percent of the 9! orders.

| Prediction (tolerance) | Measured | Verdict |
|---|---|---|
| Faster from n=7 (6 to 8) | Exhaustive faster at n=7 (1.8 ms vs 2.3 ms); branch and bound faster from n=8 | HIT |
| Operation ratio exhaustive/branch and bound at n=10 at least 20 | 6.5 (362,880 vs 55,836) | MISS |

- **What was wrong and why:** The time prediction held, but the pruning was weaker than predicted (6.5 times fewer nodes, although 14 times less time at 10 sites). A bound on the current path length alone prunes only part of the tree for Manhattan distances; a stronger bound (minimum spanning tree of the remaining sites) would prune more.

### P20. H4: vc_search vs vc_exhaustive on random trees

- **Expected winner:** vc_search
- **Reasoning:** The leaf rule solves a tree without branching; each call rebuilds the edge list.

| Prediction (tolerance) | Measured | Verdict |
|---|---|---|
| vc_search node slope 1.0 (±0.15) | 1.02 | HIT |
| vc_search time slope 2.0 (±0.4) | 2.00 | HIT |
| vc_exhaustive slower from n=10 | 741 times slower at n=16 (smaller sizes not checked separately) | HIT |

- **What was wrong and why:** No post-mortem needed.

---

## Summary

39 of 65 numerical predictions were inside their tolerance and 26 were outside. Exact operation counts (2^n, n(n-1)/2, 2n and 40n for the searches, 2^L, the BFS count) were all right. The misses fall into three groups: **constants of Python code** (P1, P2, P11, P15) were overestimated by a factor of 2 to 10; **operation definitions** (P8) were not applied consistently; and **properties of the data** that could have been read from the Iteration 1 description (P5) were assumed instead of checked. The one design flaw was the early exit of the route experiment (P7). The advantage of the faster algorithms was underestimated in P13 and P14 (closest pair 48 times, Karatsuba 4.1 times), and the pruning of the tour search (P19) was weaker than predicted. For future rounds, a ten-second pilot run on the smallest size should calibrate the constants before predictions are written.