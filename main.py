# Exact 0/1 knapsack with item conflicts, many instances a file.
# At a price p/q per unit of weight every item has a gain v*q - p*w. Taking all gains above zero (and,
# in each group of items tied by conflicts, the best conflict-free set) is the ideal choice; any other
# choice loses something. The answer is found by listing the choices that lose at most a limit, from
# both halves of the items, and matching them by weight; the limit grows until the best match is
# inside it, which proves it. Lists that grow too long take turns with a depth-first search.
import os
from _bisect import bisect_right
from _operator import truediv


# `fuel` goes through all the list work: [work left, best value known, first try].


def tied(w, gain, ties, p, fuel):
    """A group of items tied by conflicts: its largest gain, and a function listing its sets."""
    memo = {0: 0}
    lists = {0: (1e99, [(0, 0)])}
    good = sum([1 << i for i, g in enumerate(gain) if g > 0])

    def ideal(mask):
        """Largest gain of a conflict-free set inside `mask`, whose items all gain."""
        if mask in memo:
            return memo[mask]
        fuel[0] -= 4
        if fuel[0] < 0:
            raise OverflowError
        i = mask.bit_length() - 1
        rest = mask ^ 1 << i
        s = gain[i] + ideal(rest & ~ties[i])
        if rest & ties[i]:
            s = max(s, ideal(rest))
        memo[mask] = s
        return s

    def options(mask, limit):
        """Conflict-free sets inside `mask`: (weight, loss) for each losing at most `limit`."""
        if mask in lists and lists[mask][0] >= limit:
            return lists[mask][1]
        i = mask.bit_length() - 1
        rest = mask ^ 1 << i
        free = rest & ~ties[i]
        a = good & rest
        b = good & free
        d = gain[i] + (memo[b] if b in memo else ideal(b)) - (memo[a] if a in memo else ideal(a))
        out = []
        if d <= limit:
            out = options(rest, limit - d if d > 0 else limit)
            if d > 0:
                t = limit - d
                out = [(x, d + y) for x, y in out if y <= t]
        if d >= -limit:
            s = max(-d, 0)
            t = limit - s
            a = w[i]
            out = out + [(x + a, s + y) for x, y in options(free, t) if y <= t]
        fuel[0] -= 4 * len(out)
        if fuel[0] < 0:
            raise OverflowError
        if len(out) > 4:
            out = thin(out, p)
        lists[mask] = limit, out
        return out

    return ideal(good), lambda limit: options((1 << len(w)) - 1, limit)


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
    halves = [(0, 0)], [(0, 0)]
    side = 0
    for group in base:
        opts = [t for t in group if t[1] <= limit] if type(group) is list else group(limit)
        if len(opts) > 1:
            side = len(halves[0]) > len(halves[1])
        size = len(opts) * len(halves[side])
        fuel[0] -= size
        if size > 1000 and fuel[0] < 0:
            whole = False
            opts = [min(opts, key=lambda t: t[1])]  # the ideal set of the group only
        part = [(x + a, y + s) for a, s in opts for x, y in halves[side] if y + s <= limit]
        if len(part) > 200:
            part = thin(part, p)
        halves[side][:] = part
    one, two = halves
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


def search():
    """The depth-first search is in a file of its own: half the files never need it."""
    if not extra:
        with open(__file__[:-7] + 'search.py', 'rb', 0) as f:
            exec(compile(f.read(), 'search.py', 'exec'), extra)
    return extra['start'], extra['dive']


extra = {}


def answer(cap, w, v, pairs):
    size = 20000
    steps = 100
    trip = None
    fuel = [size, 0, True]
    while 1:
        try:
            return by_lists(cap, w, v, pairs, 0, fuel)
        except OverflowError:
            pass
        # the lists take too long: turn to the depth-first search for a while
        if not trip:
            start, dive = search()
            near = [0] * len(w)
            for a, b in pairs:
                near[a] |= 1 << b
                near[b] |= 1 << a
            trip = start(cap, w, v, near, sorted([i for i in range(len(w)) if w[i] <= cap], key=lambda i: -v[i] / w[i]))
        trip[0] = max(trip[0], fuel[1])
        if dive(trip, steps):
            return trip[0]
        steps *= 16
        size += size >> 1
        fuel = [size, trip[0], False]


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
        # an item in over 12 pairs needs over 12 pairs
        ties = [x.bit_count() for x in near] if len(pairs) > 12 else [0]
        top = max(ties)
        if top > 12:
            if fuel[2] and top < n - 1:
                raise OverflowError
            # an item tied to many others: answer without it, and with it but none of those
            i = ties.index(top)
            t = near[i]
            rest = [(a, b) for a, b in pairs if a != i and b != i]
            keep = [j for j in range(n) if j != i and not t >> j & 1]
            place = {j: k for k, j in enumerate(keep)}
            taken = v[i] + by_lists(cap - w[i], [w[j] for j in keep], [v[j] for j in keep],
                                    [(place[a], place[b]) for a, b in rest if a in place and b in place], plus + v[i], fuel)
            fuel[1] = max(fuel[1], plus + taken)
            w = w[:]
            w[i] = cap + 1
            return max(taken, by_lists(cap, w, v, rest, plus, fuel))
    order = sorted([i for i in range(n) if w[i] <= cap], key=ratio.__getitem__, reverse=True)
    room = cap
    ban = 0
    p = 0
    for i in order:
        if not ban >> i & 1:
            room -= w[i]
            if room < 0:
                p = ratio[i]
                break
            ban |= near[i]
    groups = []
    free = order
    if pairs:
        free = []
        seen = 0
        for i in order:
            if not near[i]:
                free.append(i)
            elif not seen >> i & 1:
                items = [i]
                part = 1 << i
                for j in items:  # grows as neighbours turn up
                    new = near[j] & ~part
                    part |= new
                    while new:
                        b = new & -new
                        new ^= b
                        items.append(b.bit_length() - 1)
                seen |= part
                fuel[0] -= 4 * len(items)
                if len(items) > 30 and fuel[2] or fuel[0] < 0:
                    raise OverflowError
                if len(items) > 30:
                    items = extra['line_up'](items, near)  # the search has run before: its file is there
                groups.append(items)
    gain = [b - p * a for a, b in zip(w, v)]
    room = cap
    total = 0
    single = []
    for i in free:
        g = gain[i]
        if g > 0:
            room -= w[i]
            total += g
            single.append((g, -w[i]))
        else:
            single.append((-g, w[i]))
    base = []
    for group in groups:
        if len(group) < 10:
            # a small group: all its conflict-free sets
            sets = [(0, 0, 0)]
            for i in group:
                a = w[i]
                g = gain[i]
                t = near[i]
                sets += [(x + a, y + g, ban | t) for x, y, ban in sets if not ban >> i & 1]
            g = max([y for x, y, ban in sets])
            sets = [(x, g - y) for x, y, ban in sets]
            total += g
            base.append(sets)
            continue
        group.reverse()  # the sets are listed from the last item down
        ties = [sum([1 << k for k, j in enumerate(group) if near[i] >> j & 1]) for i in group]
        g, sets = tied([w[i] for i in group], [gain[i] for i in group], ties, p, fuel)
        total += g
        base.append(sets)
    # value = total + p * cap - loss - p * (unused weight)
    single.sort()
    limit = single and single[min(len(single) - 1, 9)][0] or p or 1
    top = total + p * cap
    while 1:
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
        limit *= 3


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
