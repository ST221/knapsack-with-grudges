# Exact 0/1 knapsack with item conflicts, many instances a file.
# At a price p/q per unit of weight every item has a gain v*q - p*w. Taking all gains above zero (and,
# in each group of items tied by conflicts, the best conflict-free set) is the ideal choice; any other
# choice loses something. The answer is found by listing the choices that lose at most a limit, from
# both halves of the items, and matching them by weight; the limit grows until the best match is
# inside it, which proves it. Lists that grow too long take turns with a depth-first search.
import os
from bisect import bisect_right


# `fuel` goes through all the list work: [work left, best value known, first try].


def line_up(items, near):
    """Order a group so that few open items ever touch the finished ones, and number it anew."""
    todo = 0
    for i in items:
        todo |= 1 << i
    i = min(items, key=lambda j: near[j].bit_count())
    edge = 0
    order = []
    while 1:
        order.append(i)
        todo &= ~(1 << i)
        edge = (edge | near[i]) & todo
        if not edge:
            break
        least = 999
        new = edge
        far = todo & ~edge
        while new:
            b = new & -new
            new ^= b
            j = b.bit_length() - 1
            c = (near[j] & far).bit_count()
            if c < least:
                least = c
                i = j
    ties = []
    for i in order:
        t = near[i]
        ties.append(sum([1 << k for k, j in enumerate(order) if t >> j & 1]))
    return order, ties


def ideal(mask, gain, ties, memo, fuel):
    """Largest gain of a conflict-free set inside `mask`."""
    fuel[0] -= 4
    if fuel[0] < 0:
        raise OverflowError
    b = mask & -mask
    i = b.bit_length() - 1
    rest = mask ^ b
    s = memo[rest] if rest in memo else ideal(rest, gain, ties, memo, fuel)
    t = ties[i] & rest
    if t:
        rest ^= t
        g = gain[i] + (memo[rest] if rest in memo else ideal(rest, gain, ties, memo, fuel))
        if g > s:
            s = g
    else:
        s += gain[i]
    memo[mask] = s
    return s


def group_start(w, gain, ties, fuel):
    """Best gain of a group, the weight of one set that has it, and what the search needs again."""
    good = 0
    for i, g in enumerate(gain):
        if g > 0:
            good |= 1 << i
    memo = {0: 0}
    best = ideal(good, gain, ties, memo, fuel) if good else 0
    weight = 0
    m = good
    while m:
        b = m & -m
        i = b.bit_length() - 1
        rest = m ^ b
        t = rest & ~ties[i]
        if t not in memo:
            ideal(t, gain, ties, memo, fuel)
        if gain[i] + memo[t] == memo[m]:
            weight += w[i]
            m = t
        else:
            m = rest
    return best, weight, good, memo


def group_options(w, gain, ties, best, good, memo, limit, p, fuel):
    """Conflict-free sets of one group: (weight, loss) for each losing at most `limit`."""
    floor = best - limit
    states = [(0, 0, 0)]
    left = (1 << len(w)) - 1
    full = 60
    for i, g in enumerate(gain):
        b = 1 << i
        left ^= b
        good &= left
        a = w[i]
        n = ties[i]
        new = []
        fuel[0] -= 4 * len(states)
        if fuel[0] < 0:
            raise OverflowError
        for ban, weight, got in states:
            m = good & ~ban
            if got + (memo[m] if m in memo else ideal(m, gain, ties, memo, fuel)) >= floor:
                new.append((ban, weight, got))
            if not ban & b:
                ban |= n
                m = good & ~ban
                got += g
                if got + (memo[m] if m in memo else ideal(m, gain, ties, memo, fuel)) >= floor:
                    new.append((ban, weight + a, got))
        states = new
        if len(states) > full:
            # among states with the same items still allowed, drop the heavier and no better
            kinds = {}
            for ban, weight, got in states:
                kinds.setdefault(ban & left, []).append((weight, -got))
            states = [(ban, weight, -y) for ban, part in kinds.items() for weight, y in thin(part, p)]
            full = 60 + 2 * len(states)
    return [(weight, best - got) for ban, weight, got in states]


def thin(states, p):
    """Drop every state that is no lighter and no more valuable than another."""
    states.sort()
    out = []
    m = None
    for t in states:
        y = t[1] - p * t[0]
        if m is None or y < m:
            m = y
            out.append(t)
    return out


def dive(trip, steps):
    """Depth first, taking before leaving, under a fractional fill. Goes on where the last call
    stopped; true once the whole tree is done, and then trip[0] is the answer."""
    best, spare, row, stack = trip
    n = len(row)
    while stack and steps > 0:
        i, room, got, ban = stack.pop()
        while i < n:
            steps -= 1
            c = room
            s = got + spare
            for j in range(i, n):
                a, g, b, t = row[j]
                if not ban & b:
                    if a <= c:
                        c -= a
                        s += g
                    else:
                        s += g * c // a
                        break
            else:
                j = n
            if s <= best:
                break
            # take the open items before the one that breaks the fill, leaving a branch behind at
            # each; the bound holds until one of them bans a later item
            for i in range(i, j):
                a, g, b, t = row[i]
                if not ban & b:
                    stack.append((i + 1, room, got, ban))
                    room -= a
                    got += g
                    if t & ~ban:
                        ban |= t
                        i += 1
                        break
            else:
                i = j + 1
            if got > best:
                best = got
    trip[0] = best
    return not stack


def match(base, single, limit, p, room, fuel):
    """Least loss over the choices that lose at most `limit` in each half (None if none fits), and
    whether all were listed: without fuel the lists stop growing."""
    whole = True
    halves = [(0, 0)], [(0, 0)]
    side = 0
    for a0, group in base:
        if type(group) is list:
            opts = [(a, s) for s, a in group if s <= limit]
        else:
            opts = group_options(*group, limit, p, fuel)
        if len(opts) > 1:
            side = len(halves[0]) > len(halves[1])
        size = len(opts) * len(halves[side])
        fuel[0] -= size
        if size > 1000 and fuel[0] < 0:
            whole = False
            continue
        part = [(x + a - a0, y + s) for a, s in opts for x, y in halves[side] if y + s <= limit]
        if len(part) > 200:
            part = thin(part, p)
        halves[side][:] = part
    one, two = halves
    full = 100
    for s, a in single:
        if s > limit or not whole:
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
    m = None
    for x, y in one:
        y -= p * x
        if m is None or y < m:
            m = y
        low.append(m)
    best = None
    for x, y in two:
        k = bisect_right(keys, room - x)
        if k:
            y += low[k - 1] - p * x
            if best is None or y < best:
                best = y
    return best if best is None else best + p * room, whole


def start(cap, w, v, near, order):
    # ratios are ordered as floats: where those can tie wrongly, the bound gets one more
    return [0, max(v) * max(w) >> 52 > 0, [(w[i], v[i], 1 << i, near[i]) for i in order], [(0, cap, 0, 0)]]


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
    if pairs:
        near = [0] * n
        for a, b in pairs:
            if w[a] <= cap and w[b] <= cap:
                near[a] |= 1 << b
                near[b] |= 1 << a
        ties = [x.bit_count() for x in near]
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
        order = sorted([i for i in range(n) if w[i] <= cap], key=lambda i: -v[i] / w[i])
        room = cap
        ban = 0
        p = 0
        q = 1
        for i in order:
            if not ban >> i & 1:
                room -= w[i]
                if room < 0:
                    p = v[i]
                    q = w[i]
                    break
                ban |= near[i]
        groups = []
        free = []
        seen = 0
        for i in order:
            if not near[i]:
                free.append(i)
            elif not seen >> i & 1:
                new = 1 << i
                part = 0
                items = []
                while new:
                    b = new & -new
                    part |= b
                    j = b.bit_length() - 1
                    items.append(j)
                    new = (new | near[j]) & ~part
                seen |= part
                fuel[0] -= 4 * len(items)
                if len(items) > 30 and fuel[2] or fuel[0] < 0:
                    raise OverflowError
                groups.append(items if len(items) < 10 else line_up(items, near))
    else:
        free = sorted([i for i in range(n) if w[i] <= cap], key=lambda i: -v[i] / w[i])
        room = cap
        p = 0
        q = 1
        for i in free:
            room -= w[i]
            if room < 0:
                p = v[i]
                q = w[i]
                break
        groups = []
    gain = [b * q - p * a for a, b in zip(w, v)]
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
        if type(group) is list:
            # a small group: all its conflict-free sets
            sets = [(0, 0, 0)]
            for i in group:
                a = w[i]
                g = gain[i]
                t = near[i]
                sets += [(x + a, y + g, ban | t) for x, y, ban in sets if not ban >> i & 1]
            g = max([y for x, y, ban in sets])
            sets = [(g - y, x) for x, y, ban in sets]
            a = min(sets)[1]
            room -= a
            total += g
            base.append((a, sets))
            continue
        line, ties = group
        weights = [w[i] for i in line]
        gains = [gain[i] for i in line]
        g, a, good, memo = group_start(weights, gains, ties, fuel)
        room -= a
        total += g
        base.append((a, (weights, gains, ties, g, good, memo)))
    # value * q = total + p * cap - loss - p * (unused weight)
    single.sort()
    if not p and room >= 0:
        return total
    limit = single[min(len(single) - 1, 9)][0] if single else 0
    if not limit:
        limit = p or 1
    top = total + p * cap
    while 1:
        # what is known already bounds the loss worth looking at
        most = top - (fuel[1] - plus) * q
        if most < 0:
            return fuel[1] - plus
        limit = min(limit, most)
        best, whole = match(base, single, limit, p, room, fuel)
        if best is not None:
            if best < q or whole and best <= limit:
                return (top - best) // q
            fuel[1] = max(fuel[1], plus + (top - best) // q)
        if not whole:
            raise OverflowError
        if limit == most:
            return fuel[1] - plus
        limit *= 3


def main():
    name = [x for x in os.listdir('/input') if x.endswith('.in')][0]
    with open('/input/' + name, 'rb') as h:
        data = h.read()
    out = run(data)
    with open('/output/' + name[:-3] + '.out', 'wb') as h:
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
