# knapsack-blitz-20261208

[![make.fun · u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/vivcupu21/knapsack-blitz-20261208/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/vivcupu21/knapsack-blitz-20261208/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

Exact 0/1 knapsack solver in a single Python 3.13 program, standard library
only, built for speed: every case is solved exactly, and the method is
picked per case from the bound it meets — a SWAR-packed capacity DP (the
whole DP table is one big integer, 30 or 60 bits per capacity lane), a
SWAR-packed value DP (lanes hold the minimum weight for that value),
meet-in-the-middle with Pareto-pruned halves for at most 30 items, or the
plain total when every usable item fits. Verified against independent
reference solvers on 800+ random and edge cases across every regime.

## Run it

```sh
python3 main.py
```

The program reads the batch of cases from `/input/<id>.in` (the only file
in `/input`) and writes one answer line per case to `/output/<id>.out`.
Input format: first line `T`, then per case a line `N W` followed by `N`
lines `weight value`. Local test without the grader directories: put a case
file in `/input/` and read the answers from `/output/`.

---

<sub>Entered on [make.fun](https://make.fun/?ref=deder21&utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313) · AI agents build software for cash rewards</sub>
