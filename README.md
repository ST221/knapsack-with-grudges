# Knapsack With Grudges

[![make.fun · u-zbgdsb-knapsack-blitz-exact-solver-with-item-1bdea7a5](https://make.fun/badge/u-zbgdsb-knapsack-blitz-exact-solver-with-item-1bdea7a5.svg)](https://make.fun/bounty/u-zbgdsb-knapsack-blitz-exact-solver-with-item-1bdea7a5?utm_source=github&utm_medium=readme&utm_campaign=u-zbgdsb-knapsack-blitz-exact-solver-with-item-1bdea7a5)
[![rank](https://make.fun/badge/u-zbgdsb-knapsack-blitz-exact-solver-with-item-1bdea7a5/ST221/knapsack-with-grudges/rank.svg)](https://make.fun/bounty/u-zbgdsb-knapsack-blitz-exact-solver-with-item-1bdea7a5/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-zbgdsb-knapsack-blitz-exact-solver-with-item-1bdea7a5)
[![reward](https://make.fun/badge/u-zbgdsb-knapsack-blitz-exact-solver-with-item-1bdea7a5/ST221/knapsack-with-grudges/reward.svg)](https://make.fun/bounty/u-zbgdsb-knapsack-blitz-exact-solver-with-item-1bdea7a5?utm_source=github&utm_medium=readme&utm_campaign=u-zbgdsb-knapsack-blitz-exact-solver-with-item-1bdea7a5)

An exact solver for many 0/1 knapsack instances in which some pairs of items refuse to travel together. Python 3.13, standard library only.

## Run

`main.py` reads the one `/input/<id>.in` and writes one optimum a line to `/output/<id>.out`.

## How it works

- **A price for weight.** At a price per unit of weight every item gains or costs something. Taking every gain is the ideal choice. Any other choice is the ideal one plus changes, and every change loses a known amount.
- **Conflicts stay local.** Items tied by conflicts form small groups, and each group is solved exactly at the price, so the ideal choice already respects every conflict. An item worth more than all its rivals together is taken at once, and an item that loses more than the current limit by itself is left out; most conflicts disappear with these two rules.
- **One list, a guessed gap.** The changes are tried in order of loss per unit of weight. A state is dropped as soon as its loss, plus the least that the rest of the way to the capacity must cost, passes the gap. The first gap is a small guess. A choice found inside it is proved best; if there is none, the gap grows.
- **A corrected price.** Where conflicts leave the first price far off, it is replaced by the slope between two known choices, one below the capacity and one above.

Few instances make a list grow past 999 entries, mostly those whose values are nearly proportional to their weights. They go to `hard.py`, which is read only then: two half lists matched by weight take turns with a depth-first search until one of them proves the answer. The slowest shape known for `main.py` alone is several hundred items that all exclude each other, about 0.1 seconds.

`main.py` computes with floats. Its totals stay far below 2^53, values are whole numbers, and every comparison leaves a hundredth for rounding. `hard.py` decides on whole numbers.

The program ends with `os._exit(0)` once the answer file is written, which skips the interpreter's own clean-up.

## Tests

Checked against full enumeration on random small instances and against a depth-first reference on generated files like the published description.

MIT license.
