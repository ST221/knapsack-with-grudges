# Exact 0/1 knapsack with item conflicts, many instances a file.
# At a price p per unit of weight every item has a gain v - p*w. Taking all gains above zero (and,
# in each group of items tied by conflicts, the best conflict-free set) is the ideal choice; any other
# choice loses something. The answer is found by listing the choices that lose at most a limit, from
# both halves of the items, and matching them by weight; the limit grows until the best match is
# inside it, which proves it. An item that loses more than the limit by itself is in none of those
# choices, so it is left out first, and most conflicts go with it. Lists that grow too long take
# turns with a depth-first search.
import os
from _bisect import bisect_right
from _operator import truediv


# `fuel` goes through all the list work: [work left, best value known, first try].


def thin(states, p):
    """Drop every state that is no lighter and no more valuable than another."""
    states.sort()
    out = []
    m = 1e99
    for t in states:
        y = t[1] - p * t[0]
        if y < m:
            m = y - .5
            out.append(t)
    return out


def match(base, single, limit, p, room, fuel):
    """Least loss over the choices that lose at most `limit` in each half (huge if none fits), and
    whether all were listed: without fuel the lists stop growing."""
    whole = True
    one = [(0, 0)]
    two = [(0, 0)]
    for group in base:
        if len(one) > len(two):
            one, two = two, one
        opts = [t for t in group if t[1] <= limit] if type(group) is list else group(limit)
        size = len(opts) * len(one)
        fuel[0] -= size
        if size > 1000 and fuel[0] < 0:
            whole = False
            opts = [min(opts, key=lambda t: t[1])]  # the ideal set of the group only
        one = [(x + a, y + s) for a, s in opts for x, y in one if y + s <= limit]
        if len(one) > 200:
            one = thin(one, p)
    full = 100
    # large losses first: the lists stay short for longest
    for s, a in reversed(single[:bisect_right(single, (limit, 1 << 60))]):
        if not whole:
            break
        if len(one) > len(two):
            one, two = two, one
        t = limit - s
        one += [(x + a, y + s) for x, y in one if y <= t]
        if len(one) > full:
            fuel[0] -= 4 * len(one)
            one = thin(one, p)
            if fuel[0] < 0:
                whole = False
            full = 2 * len(one) + 100
    one.sort()
    keys = [x for x, _ in one]
    low = []
    m = 1e99
    for x, y in one:
        y -= p * x
        if y < m:
            m = y
        low.append(m)
    best = 1e99
    for x, y in two:
        k = bisect_right(keys, room - x)
        if k:
            y += low[k - 1] - p * x
            if y < best:
                best = y
    return best + p * room, whole


def rare(name):
    """A function of search.py, which is read only when an instance needs it."""
    if name not in globals():
        with open(__file__[:-7] + 'search.py', 'rb', 0) as f:
            exec(compile(f.read(), 'search.py', 'exec'), globals())
    return globals()[name]


def answer(cap, w, v, pairs):
    fuel = [20000, 0, True]
    try:
        return by_lists(cap, w, v, pairs, 0, fuel)
    except OverflowError:
        return rare('turns')(cap, w, v, pairs, fuel)


def by_lists(cap, w, v, pairs, plus, fuel):
    """The answer, or fuel[1] - plus when that is no less; `plus` is the value taken before."""
    n = len(w)
    fuel[0] -= 12 * (n + len(pairs))
    if fuel[0] < 0:
        raise OverflowError
    ratio = list(map(truediv, v, w))
    near = [0] * n
    if pairs:
        for a, b in pairs:
            if w[a] <= cap and w[b] <= cap:
                near[a] |= 1 << b
                near[b] |= 1 << a
        # an item in over 16 pairs needs over 16 pairs
        ties = [x.bit_count() for x in near] if len(pairs) > 16 else [0]
        top = max(ties)
        if top > 16:
            i = ties.index(top)
            if top < n - 1:
                if fuel[2]:
                    raise OverflowError
                return rare('hub')(cap, w, v, pairs, plus, fuel, near[i], i)
            # tied to every other item: alone, or not at all
            fuel[1] = max(fuel[1], plus + v[i])
            w = w[:]
            w[i] = cap + 1
            return max(v[i], by_lists(cap, w, v, pairs, plus, fuel))
    order = sorted([i for i in range(n) if w[i] <= cap], key=ratio.__getitem__, reverse=True)
    room = cap
    ban = 0
    p = 0
    k = 0
    for i in order:
        if not ban >> i & 1:
            room -= w[i]
            if room < 0:
                p = ratio[i]
                break
            ban |= near[i]
        k += 1
    gain = [b - p * a for a, b in zip(w, v)]
    # first limit: the 10th smallest loss among the items next to the break
    small = sorted([abs(gain[i]) for i in (order[max(k - 12, 0):k + 12] if p else order)])
    limit = small and small[min(len(small) - 1, 9)] or p or 1
    far = 0
    while 1:
        if limit > far:
            # an item that loses more than `far` by itself is in no set that loses less: without
            # those, most ties are gone
            far = 2 * limit
            total, room, base, single = split(cap, w, near, gain, p, far, [i for i in order if gain[i] >= -far], pairs, fuel)
            # value = total + p * cap - loss - p * (unused weight)
            top = total + p * cap
        # values are whole numbers: a set better than the known one loses at least one unit less
        # (.9 leaves room for rounding, which stays far below .05)
        most = top - fuel[1] + plus - .9
        if most < 0:
            return fuel[1] - plus
        limit = min(limit, most)
        best, whole = match(base, single, limit, p, room, fuel)
        if best < 1e99:
            good = round(top - best)
            if best < .9 or whole and best < limit + .9:
                return good
            fuel[1] = max(fuel[1], plus + good)
        if not whole:
            raise OverflowError
        if limit == most:
            return fuel[1] - plus
        limit *= 2


def split(cap, w, near, gain, p, far, order, pairs, fuel):
    """The ideal choice among the items of `order`: its gain and the room it leaves; then what the
    groups of tied items and the items without ties can change, as (weight, loss)."""
    room = cap
    total = 0
    base = []
    if pairs:
        free = []
        left = sum([1 << i for i in order])
        seen = 0
        for i in order:
            if not near[i] & left:
                free.append(i)
            elif not seen >> i & 1:
                items = [i]
                part = 1 << i
                for j in items:  # grows as neighbours turn up
                    new = near[j] & left & ~part
                    part |= new
                    while new:
                        b = new & -new
                        new ^= b
                        items.append(b.bit_length() - 1)
                seen |= part
                fuel[0] -= 4 * len(items)
                if len(items) > 30 and fuel[2] or fuel[0] < 0:
                    raise OverflowError
                # all conflict-free sets of the group, gaining items first; a set goes when even all
                # gains to come leave it more than `far` behind the best. Weights count from the best
                items.sort(key=gain.__getitem__, reverse=True)
                rest = sum([gain[i] for i in items if gain[i] > 0])
                sets = [(0, 0, 0)]
                for i in items:
                    a = w[i]
                    g = gain[i]
                    t = near[i]
                    if g > 0:
                        rest -= g
                    sets += [(y + g, x + a, ban | t) for y, x, ban in sets if not ban >> i & 1]
                    if len(sets) > 16:
                        t = max(sets)[0] - rest - far - .1  # .1 for rounding
                        sets = [one for one in sets if one[0] >= t]
                        if len(sets) > 1000:
                            break
                else:
                    fuel[0] -= len(sets)
                    g, a, t = max(sets)
                    total += g
                    room -= a
                    sets = [(x - a, g - y) for y, x, ban in sets if g - y <= far]
                    if len(sets) > 4:
                        sets = thin(sets, p)
                    if sets != [(0, 0)]:  # the one set left may be lighter than the best counted
                        base.append(sets)
                    continue
                g, sets = rare('tied')(items, w, gain, [x & left for x in near], p, fuel)
                total += g
                base.append(sets)
        order = free
    single = []
    for i in order:
        g = gain[i]
        if g > 0:
            room -= w[i]
            total += g
            if g <= far:
                single.append((g, -w[i]))
        else:
            single.append((-g, w[i]))
    single.sort()
    return total, room, base, single


def main():
    name = os.listdir('/input')[0]
    with open('/input/' + name, 'rb', 0) as h:
        data = h.read()
    out = run(data)
    with open('/output/' + name[:-3] + '.out', 'wb', 0) as h:
        h.write(out)
    os._exit(0)


def run(data):
    t = list(map(int, data.split()))
    q = 1
    out = []
    for _ in range(t[0]):
        n, cap, m = t[q:q + 3]
        q += 3
        e = q + 2 * n
        w = t[q:e:2]
        v = t[q + 1:e:2]
        q = e + 2 * m
        out.append(answer(cap, w, v, list(zip(t[e:q:2], t[e + 1:q:2]))))
    return b'%d\n' * len(out) % tuple(out)


if __name__ == '__main__':
    main()
