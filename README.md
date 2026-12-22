# Knapsack With Grudges

[![make.fun · u-zbgdsb-knapsack-blitz-exact-solver-with-item-1bdea7a5](https://make.fun/badge/u-zbgdsb-knapsack-blitz-exact-solver-with-item-1bdea7a5.svg)](https://make.fun/bounty/u-zbgdsb-knapsack-blitz-exact-solver-with-item-1bdea7a5?utm_source=github&utm_medium=readme&utm_campaign=u-zbgdsb-knapsack-blitz-exact-solver-with-item-1bdea7a5)
[![rank](https://make.fun/badge/u-zbgdsb-knapsack-blitz-exact-solver-with-item-1bdea7a5/ST221/knapsack-with-grudges/rank.svg)](https://make.fun/bounty/u-zbgdsb-knapsack-blitz-exact-solver-with-item-1bdea7a5/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-zbgdsb-knapsack-blitz-exact-solver-with-item-1bdea7a5)
[![reward](https://make.fun/badge/u-zbgdsb-knapsack-blitz-exact-solver-with-item-1bdea7a5/ST221/knapsack-with-grudges/reward.svg)](https://make.fun/bounty/u-zbgdsb-knapsack-blitz-exact-solver-with-item-1bdea7a5?utm_source=github&utm_medium=readme&utm_campaign=u-zbgdsb-knapsack-blitz-exact-solver-with-item-1bdea7a5)

An exact solver for many 0/1 knapsack instances in which some pairs of items refuse to travel together. Python 3.13, standard library only.

## Run

`main.py` reads the one `/input/<id>.in` and writes one optimum a line to `/output/<id>.out`.

## How it works

- **A price for weight.** At a price per unit of weight every item gains or costs something. Taking every gain is the ideal choice, and every other choice loses a known amount.
- **Conflicts stay local.** Items tied by conflicts form small groups. Each group lists its conflict-free sets that lose little, so the rest of the search never sees a conflict. An item that loses more than the current limit by itself cannot be in any better choice, so it is left out before the groups are formed, and most conflicts disappear with it. An item tied to many others is settled first, once taken and once left out.
- **Few losses, two halves.** The choices that lose at most a limit are listed in two halves and matched by weight. If the best match loses no more than the limit, nothing outside the lists can beat it; otherwise the limit grows. The lists work on a budget. When it runs out, a depth-first search with a fractional bound takes a turn, and the two alternate until one of them proves the answer.

`main.py` holds the lists. `search.py` holds the depth-first search, the split at an item tied to many others and the listing of large groups, and is read only when an instance needs it.

All arithmetic is on exact integers.

## Tests

Checked against full enumeration on random small instances and against a depth-first reference on generated files like the published description.

MIT license.
