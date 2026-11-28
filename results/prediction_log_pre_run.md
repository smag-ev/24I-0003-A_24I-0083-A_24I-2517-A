# Prediction Log

All predictions below were written on 2026-11-27 at 15:30 PKT, before any experiment of Iteration 2 was executed. The pre-run version is kept unchanged in `results/prediction_log_pre_run.md`; the post-run records are appended to each entry afterwards. Sizes are listed in `src/lifeline/experiments.py`. Time predictions assume the reference machine of the README (2 vCPU container, CPython, single thread).

Notation: n is the instance size of the experiment, "slope" is the least-squares log-log exponent of the median time (or operation count) against n, and a tolerance is given for every number.

---

## Round 1 — Modules A, C, D (selection, scheduling, queue)

**A1_small (exhaustive vs knapsack_dp vs greedy_ratio, n = 10..22).**
- Winner for n >= 14: knapsack_dp; greedy_ratio is the fastest at every size but loses value on trap-like inputs.
- Exhaustive operations = 2^n exactly (n = 20 gives 1,048,576; tolerance 0 percent). Exhaustive median time at n = 20: 2 s (tolerance 1 to 4 s). n = 22 is predicted to finish below the 10 s limit (about 8 s, tolerance 4 to 14 s), so a DNF is possible but not expected.
- Reasoning: the recursion enumerates 2^n leaves with a constant of about 1 to 2 microseconds per node.

**A2_scale (knapsack_dp vs greedy_ratio, n = 100..1600, W = total weight / 4).**
- Winner on time: greedy_ratio. Winner on value: knapsack_dp.
- Slope of knapsack_dp time: 2.0 (tolerance 0.25), because the table has n x W cells and W grows with n. Slope of greedy_ratio time: 1.1 (tolerance 0.2).
- Greedy value / DP value at n = 1600: at least 0.99. DP median time at n = 1600: 3 s (tolerance 1 to 8 s).
- Reasoning: the DP cost is n x W with W proportional to n; the greedy cost is one sort. Large random instances have many small crates, so the ratio rule fills the truck almost completely.

**C1_small (exhaustive vs eft_greedy, n = 8..18).** Winner: eft_greedy at every size; exhaustive growth base between 1.3 and 2.0 per additional window (compatibility pruning removes part of the 2^n tree).

**C2_scale (eft_greedy, earliest_start, weighted_dp, n = 250..4000).**
- Slopes of time: 1.1 (tolerance 0.2) for eft_greedy and for weighted_dp, because both are dominated by one sort.
- earliest_start selects 10 to 40 percent fewer windows than eft_greedy at n = 4000.
- weighted_dp is 3 to 8 times slower than eft_greedy (binary search and table).

**D1_stream (heap_queue vs insertion_list, pooled alarm stream).** Pooled streams arrive at about one alarm per tick, so the backlog stays small. Predicted: insertion_list is as fast or faster than heap_queue (ratio of times insertion/heap between 0.3 and 1.2 at n = 4000); a tie within noise is acceptable.

**D2_burst (all alarms at tick 0).**
- Winner on operations: heap_queue. Operations at n = 4000: heap about 250,000 (tolerance 150,000 to 450,000), insertion about 8,000,000 (tolerance 4 to 12 million).
- Slope of operations: heap 1.15 (tolerance 0.1), insertion 2.0 (tolerance 0.1).
- Time ratio insertion/heap at n = 4000: 5 (tolerance 2 to 12). The ratio of times is lower than the ratio of operations because the heap is implemented in Python with a larger constant per operation.

---

## Round 2 — Modules B and F (graphs, synthetic connected graphs with E = 3V)

**B1_scale (dijkstra vs bfs, V = 250..4000).**
- Operation counts at V = 4000: bfs about 28,000 (tolerance 10 percent, from 2E + V); dijkstra about 45,000 (tolerance 30 percent).
- Slopes of time: 1.0 for bfs and 1.1 for dijkstra (tolerance 0.15 each). Time ratio dijkstra/bfs: 3 (tolerance 1.5 to 6).
- Winner on time: bfs; winner on answer quality: dijkstra (bfs does not minimise the cost). The extra cost is the price of correctness on the cost objective.

**F1_scale (kruskal vs prim_heap, V = 250..4000).**
- Winner: kruskal, by a factor of 3 (tolerance 1.5 to 6) at V = 4000 in time, since its sort runs in compiled code while Prim runs a Python heap.
- Operation counts at V = 4000: kruskal about 40,000 (tolerance 40 percent); prim about 100,000 (tolerance 40 percent). Both costs agree on the cable total (exact equality).
- Slopes of time: 1.1 (tolerance 0.15) for both.

---

## Round 3 — Modules E and I (strings, geometry, long numbers)

**E1_nearmiss (kmp vs naive_search, case 24-49 log, 40-symbol pattern, n = 3,000..48,000).**
- kmp character comparisons = 2n (tolerance 5 percent); naive about 39n (tolerance 10 percent); operation ratio 19.5 (tolerance 15 to 22).
- Time ratio naive/kmp at n = 48,000: 8 (tolerance 4 to 15). Slopes: 1.0 (tolerance 0.05) for both.

**E2_typical (kmp vs naive_search, pooled logs, 12-symbol pattern).** Operation counts differ by less than 10 percent. Winner on time: naive_search by 1.0 to 1.6 times, since KMP has the extra table and while-loop.

**E3_edit (edit_dp, random strings, n = 50..800).** Slope of operations: 2.00 (tolerance 0.02); slope of time: 2.0 (tolerance 0.15). Median time at n = 800: 0.4 s (tolerance 0.2 to 0.9 s).

**E4_huffman (n = 5,000..80,000).** Slope of time: 1.0 (tolerance 0.1). Not asked to compare with another time algorithm; the encoded length is expected to be 5.1 bits per symbol (tolerance 4.5 to 5.5) against 6 bits for a fixed code.

**I1_closest (closest_dc vs brute_force, n = 125..2000).**
- Brute-force operations = n(n-1)/2 exactly (slope 2.0). closest_dc slope of time: 1.2 (tolerance 0.2).
- Crossover in time: between n = 125 and n = 500. At n = 2000 closest_dc is 12 times faster (tolerance 5 to 40).

**I2_mult (karatsuba vs grade_school, 64..2048 digits).**
- Digit-multiplication slope: karatsuba 1.55 (tolerance 0.15); grade_school 2.00 (exact).
- Time crossover: Karatsuba wins only from about 1024 digits (tolerance: between 512 and 2048 digits), because list additions and subtractions cost more than the saved digit products at small sizes. At 2048 digits karatsuba is 1.3 times faster (tolerance 0.8 to 2.5).

---

## Round 4 — Modules G and H (dynamic programming and hard questions)

**G1_chain (mcm_dp, n = 16..256).** Operations (cells) slope 2.00 (tolerance 0.02) as defined in the README; time slope 2.8 (tolerance 0.3), because each cell runs an inner loop over the split point. Time at n = 256: 1.5 s (tolerance 0.8 to 4 s). **G1_small:** mcm_exhaustive calls grow with a base of about 3 per matrix (tolerance 2.5 to 3.5); mcm_dp is faster from n = 8.

**G2_drum (rod_dp, L = 50..800).** Operation slope 2.00 (tolerance 0.02); time slope 2.0 (tolerance 0.15). **G2_small:** rod_exhaustive calls = 2^L exactly.

**H1 (satisfiability).**
- sat_backtracking solves planted instances up to 320 switches with no DNF; its node count stays below 5,000 at n = 320 (tolerance: below 20,000).
- sat_exhaustive operations lie between 2^(n-4) and 2^n and fluctuate with the planted assignment; the semi-log fit is expected to be poor (R^2 below 0.9) for this reason.

**H2 (rations).** subset_backtracking has no DNF up to n = 400 with the planted target; nodes at n = 400 between 400 and 50,000. subset_exhaustive operations between 2^(n-4) and 2^n, again with a noisy fit.

**H3 (tour).** tour_branch_bound is faster than tour_exhaustive from n = 7 (tolerance: crossover between n = 6 and n = 8); at n = 10 the operation ratio exhaustive/branch-and-bound is at least 20 (exhaustive evaluates 9! = 362,880 orders).

**H4 (vertex cover).** On random trees the leaf rule finds the optimum without branching: vc_search nodes grow with slope 1.0 (tolerance 0.15) and time with slope 2.0 (tolerance 0.4), because every call rebuilds the edge list. vc_exhaustive grows with C(n, k); it is slower than vc_search at every size from n = 10.
