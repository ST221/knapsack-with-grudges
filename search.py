# What few instances need: a depth-first search with a fractional bound, for lists that grow too long;
# the split at an item tied to many others; and the listing of large groups. main.py reads it when
# the first such instance turns up, and it runs in the namespace of main.py.


def masks(n, pairs):
    """For every item the items it is tied to, as bits."""
    near = [0] * n
    for a, b in pairs:
        near[a] |= 1 << b
        near[b] |= 1 << a
    return near


def turns(cap, w, v, pairs, fuel):
    """The lists take too long: the depth-first search and the lists take turns, each longer than the last."""
    size = 20000
    steps = 100
    trip = start(cap, w, v, masks(len(w), pairs), sorted([i for i in range(len(w)) if w[i] <= cap], key=lambda i: -v[i] / w[i]))
    while 1:
        trip[0] = max(trip[0], fuel[1])
        if dive(trip, steps):
            return trip[0]
        steps *= 16
        size *= 2
        fuel = [size, trip[0], False]
        try:
            return hub(cap, w, v, pairs, 0, fuel)
        except OverflowError:
            pass


def hub(cap, w, v, pairs, plus, fuel):
    """by_lists(), but an item tied to over 16 others is split off first: the answer without it, and
    with it but none of those."""
    near = masks(len(w), [(a, b) for a, b in pairs if w[a] <= cap and w[b] <= cap])
    t = max(near, key=int.bit_count, default=0)
    if t.bit_count() < 17:
        return by_lists(cap, w, v, pairs, plus, fuel)  # charges for the pairs itself
    fuel[0] -= 12 * (len(w) + len(pairs))
    if fuel[0] < 0:
        raise OverflowError
    i = near.index(t)
    rest = [(a, b) for a, b in pairs if a != i and b != i]
    keep = [j for j in range(len(w)) if j != i and not t >> j & 1]
    place = {j: k for k, j in enumerate(keep)}
    taken = v[i] + hub(cap - w[i], [w[j] for j in keep], [v[j] for j in keep],
                       [(place[a], place[b]) for a, b in rest if a in place and b in place], plus + v[i], fuel)
    fuel[1] = max(fuel[1], plus + taken)
    w = w[:]
    w[i] = cap + 1
    return max(taken, hub(cap, w, v, rest, plus, fuel))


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


def tied(items, w, gain, near, p, fuel):
    """A large group of items tied by conflicts: its largest gain, and a function listing its sets."""
    items = line_up(items, near)
    items.reverse()  # the sets are listed from the last item down
    ties = [sum([1 << k for k, j in enumerate(items) if near[i] >> j & 1]) for i in items]
    w = [w[i] for i in items]
    gain = [gain[i] for i in items]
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
