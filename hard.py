# The way out for the few instances whose lists grow too long in main.py; it runs in the namespace of
# main.py and is read only when one turns up. Mostly these are instances whose values are nearly
# proportional to their weights.
#
# by_lists() lists the choices that lose at most a limit from two halves of the items and matches
# them by weight, and the limit grows. The lists have a budget (`fuel`: work left, best value known,
# first try). When it runs out, a depth-first search with a fractional bound takes turns with them
# until one of the two proves the answer. All numbers that decide are whole.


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


def by_lists(cap, w, v, pairs, plus, fuel):
    """The answer, or fuel[1] - plus when that is no less; `plus` is the value taken before."""
    n = len(w)
    # for every item the items it is tied to, as bits
    bans = [0] * n
    for a, b in pairs:
        bans[a] |= 1 << b
        bans[b] |= 1 << a
    order = range(n)
    if len(pairs) > n - 2 or max(w) > cap:
        # items that are too heavy, or tied to every other (alone, or not at all), are made so bad
        # that they are always left out
        v = v[:]
        for i in order:
            if w[i] > cap:
                v[i] = -1e30
            elif bans[i].bit_count() == n - 1:
                fuel[1] = max(fuel[1], plus + v[i])
                v[i] = -1e30
        order = [i for i in order if v[i] > 0]
    ratio = [b / a for a, b in zip(w, v)]
    order = sorted(order, key=ratio.__getitem__, reverse=True)
    # the price: that of the item that breaks a fill in this order
    ban = p = k = 0
    room = cap
    for k, i in enumerate(order):
        if not ban >> i & 1:
            room -= w[i]
            if room < 0:
                p = ratio[i]
                break
            ban |= bans[i]
    gain = [b - p * a for a, b in zip(w, v)]
    # first limit: the 11th smallest loss among the items next to the break
    small = sorted([abs(gain[i]) for i in order[p and max(k - 12, 0):k + 12]])[:11]
    limit = small and small[-1] or p or 1
    while 1:
        # an item that loses more than the limit by itself is in no set that loses less: without
        # those, most ties are gone
        room = cap
        total = 0
        low = -limit
        # least loss over the choices that lose at most limit in each half
        one = [(0, 0)]
        two = [(0, 0)]
        # the items still tied to another, as bits
        tie = 0
        for a, b in pairs:
            if gain[a] >= low and gain[b] >= low:
                tie |= 1 << a | 1 << b
        todo = tie
        while todo:
            i = todo.bit_length() - 1
            items = [i]
            todo ^= 1 << i
            for j in items:  # grows as neighbours turn up
                new = bans[j] & todo
                todo ^= new
                while new:
                    b = new & -new
                    new ^= b
                    items.append(b.bit_length() - 1)
            if len(items) > 30 and fuel[2]:
                raise OverflowError
            # all conflict-free sets of the group, gaining items first; a set goes when even all
            # gains to come leave it more than `limit` behind the best. Weights count from the best
            sets = [(0, 0, 0)]
            items.sort(key=gain.__getitem__, reverse=True)
            rest = sum([gain[i] for i in items if gain[i] > 0])
            for i in items:
                a = w[i]
                g = gain[i]
                t = bans[i]
                if g > 0:
                    rest -= g
                sets += [(y + g, x + a, ban | t) for y, x, ban in sets if not ban >> i & 1]
                if len(sets) > 16:
                    t = max(sets)[0] - rest - limit - .1  # .1 for rounding
                    sets = [one for one in sets if one[0] >= t]
                    if len(sets) > 1000:
                        break
            else:
                g, a, t = max(sets)
                sets = [(x - a, g - y) for y, x, ban in sets if g - y <= limit]
                room -= a
                if len(sets) > 4:
                    sets = thin(sets, p)
            if len(sets) > 1000:
                # a large group: tied() lists it
                g, sets = tied(items, w, gain, bans, p, fuel)
                sets = sets(limit)
            total += g
            if sets != [(0, 0)]:  # the one set left may be lighter than the best counted
                if len(one) > len(two):
                    one, two = two, one
                fuel[0] -= len(sets) * len(one)
                if fuel[0] < 0:
                    raise OverflowError
                one = [(x + a, y + s) for a, s in sets for x, y in one if y + s <= limit]
                if len(one) > 200:
                    one = thin(one, p)
        single = []
        for g, a, t in zip(gain, w, bans):
            if g >= low and not t & tie:
                if g > 0:
                    room -= a
                    total += g
                    if g <= limit:
                        single.append((g, -a))
                else:
                    single.append((-g, a))
        single.sort()
        # value = total + p * cap - loss - p * (unused weight)
        top = total + p * cap
        # values are whole numbers: a set better than the known one loses at least one unit less
        # (.9 leaves room for rounding, which stays far below .05)
        most = top - fuel[1] + plus - .9
        if most < 0:
            return fuel[1] - plus
        limit = min(limit, most)
        full = 100
        # large losses first: the lists stay short for longest
        for s, a in reversed(single):
            if len(one) > len(two):
                one, two = two, one
            t = limit - s
            one += [(x + a, y + s) for x, y in one if y <= t]
            if len(one) > full:
                fuel[0] -= 4 * len(one)
                one = thin(one, p)
                if fuel[0] < 0:
                    break  # not all are listed: the best match may still be the answer
                full = 2 * len(one) + 100
        one = thin(one, p)
        # both lists by weight, one from its heavy end: the best partner only moves up
        one.append((1e99, 0))
        two.sort(reverse=True)
        best = 1e99
        k = 0
        for x, y in two:
            x = room - x
            while one[k][0] <= x:
                k += 1
            if k and y < best:
                a, s = one[k - 1]
                y += s + p * (x - a)
                if y < best:
                    best = y
        good = round(top - best)
        if best < .9 or fuel[0] >= 0 and best < limit + .9:
            return good
        fuel[1] = max(fuel[1], plus + good)
        if fuel[0] < 0:
            raise OverflowError
        # the total is the same in every round, so a set better than the known one loses at most
        # `most` in the next round too, and lists up to there are enough
        most = top - fuel[1] + plus - .9
        if limit >= most:
            return fuel[1] - plus
        limit = min(2 * limit, most + .05)  # more than rounding can move `most`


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
        return by_lists(cap, w, v, pairs, plus, fuel)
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


def hard(cap, items, rivals):
    """The way out for main.py: the same instance in the form by_lists() takes."""
    items = sorted(items, key=lambda t: t[3])  # as in the file
    place = {t[3]: k for k, t in enumerate(items)}
    w = [int(t[1]) for t in items]
    v = [int(t[2]) for t in items]
    pairs = [(place[a], place[b]) for a in rivals if a in place for b in rivals[a] if a < b and b in place]
    cap = int(cap)
    fuel = [20000, 0, True]
    try:
        return by_lists(cap, w, v, pairs, 0, fuel)
    except OverflowError:
        return turns(cap, w, v, pairs, fuel)
