# Depth-first search with a fractional bound, for instances whose lists grow too long.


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
