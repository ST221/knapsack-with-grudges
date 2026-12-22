# What few instances need: a depth-first search with a fractional bound, for lists that grow too long,
# and the split at an item tied to many others. Runs in the namespace of main.py.


def turns(cap, w, v, pairs, fuel):
    """The lists take too long: the depth-first search and the lists take turns, each longer than the last."""
    size = 20000
    steps = 100
    near = [0] * len(w)
    for a, b in pairs:
        near[a] |= 1 << b
        near[b] |= 1 << a
    trip = start(cap, w, v, near, sorted([i for i in range(len(w)) if w[i] <= cap], key=lambda i: -v[i] / w[i]))
    while 1:
        trip[0] = max(trip[0], fuel[1])
        if dive(trip, steps):
            return trip[0]
        steps *= 16
        size += size >> 1
        fuel = [size, trip[0], False]
        try:
            return by_lists(cap, w, v, pairs, 0, fuel)
        except OverflowError:
            pass


def hub(cap, w, v, pairs, plus, fuel, t, i):
    """Item i is tied to many others, t: answer without it, and with it but none of those."""
    rest = [(a, b) for a, b in pairs if a != i and b != i]
    keep = [j for j in range(len(w)) if j != i and not t >> j & 1]
    place = {j: k for k, j in enumerate(keep)}
    taken = v[i] + by_lists(cap - w[i], [w[j] for j in keep], [v[j] for j in keep],
                            [(place[a], place[b]) for a, b in rest if a in place and b in place], plus + v[i], fuel)
    fuel[1] = max(fuel[1], plus + taken)
    w = w[:]
    w[i] = cap + 1
    return max(taken, by_lists(cap, w, v, rest, plus, fuel))


def start(cap, w, v, near, order):
    # ratios are ordered as floats: where those can tie wrongly, the bound gets one more
    return [0, max(v) * max(w) >> 52 > 0, [(w[i], v[i], 1 << i, near[i]) for i in order], [(0, cap, 0, 0)]]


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


def line_up(items, near):
    """Order a group so that few open items ever touch the finished ones,
    so that the memory of ideal() stays small."""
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
    return order
