# Exact 0/1 knapsack with item conflicts, many instances a file.
#
# At a price per unit of weight every item has a gain, value - price * weight. Taking every gain above
# zero, and in each group of items tied by conflicts the best conflict-free set, is the ideal choice:
# it is worth at least as much as any set of any weight. Every other choice is the ideal one plus
# changes, and each change costs a loss of zero or more. The answer is the cheapest list of changes
# that brings the weight down to the capacity.
#
# The changes are tried in order of loss per unit of weight. A state is (loss so far, weight over the
# capacity). What is still to come costs at least t for every unit the weight is off, so a state
# whose loss and distance already pass the gap is dropped. The gap is a small guess first: a set found
# inside it is proved best, and if there is none the gap grows.
#
# The few instances whose lists grow too long go to hard.py, which is read only then.
import posix as os


def solve(C, I, N, l=0, X=0, Y=0, F=1e99, E=0, H=9):
    """The best value. I: items as (ratio, weight, value, number), best ratio first; N: number -> its rivals.

    X, Y: weight and value of a set within the capacity C; F, E: the same for one over it. The price is
    corrected to the slope between them, at most H times.
    """
    # Short names, because compiling this file is a good part of a run:
    # l price, h usual weight of an item, g limit of loss, e gap still open, z least loss of a set found;
    # u value of the ideal set at the capacity, b its weight over the capacity; U, B the same for the
    # taken items without rivals; Q room, G value, c number, k position of the fill, O ruled out;
    # A changes, K items with rivals, T one group, S and R lists of sets or states, M items to come;
    # r ratio, w weight, v value, i and j numbers, x gain or loss, t loss per unit of weight.

    # Fill in order of ratio, passing over what is ruled out. Without a price the first item that
    # does not fit sets it; with a price the fill stops there.
    Q = 1e99 if l else C
    B = -C  # weight over the capacity, and value, of the taken items without rivals
    U = k = G = c = 0
    q = l
    O = set()
    for r, w, v, i in I:
        if i not in O:
            if w > Q or r <= l:
                q = l or r
                break
            Q -= w
            G += v
            c += 1
            if i in N:
                O.update(N[i])
            else:
                U += v
                B += w
        k += 1
    if not l:
        X = C - Q
        Y = G
    l = q
    h = C / (c + 1)
    g = 1 + 11 * l * h / (len(I) - k + c + 1)
    z = 1e15  # smallest loss of a set found so far
    while 1:
        u = U - l * B
        b = B
        # changes: (loss per weight, group, loss, change of weight); first the items without rivals
        A = [(r - l, i, (r - l) * w, -w) for r, w, v, i in I[:k] if v - l * w <= g and i not in N]
        A += [(l - r, i, (l - r) * w, w) for r, w, v, i in I[k:] if l * w - v <= g and i not in N]
        # an item with rivals that loses more than the limit by itself is in no set of interest
        K = N and {i: (x, w) for r, w, v, i in I if i in N and (x := v - l * w) >= -g}
        for i in [*K]:
            if i in K:
                x, w = K[i]
                if x > g:
                    for j in N[i]:
                        if j in K:
                            y = K[j][0]
                            if y > 0:
                                x -= y
                if x > g:
                    # worth more than all its rivals together, by over the limit: it is in
                    u += K.pop(i)[0]
                    b += w
                    for j in N[i]:
                        K.pop(j, 0)
        while K:
            # one group: its conflict-free sets as (gain, weight, items ruled out as bits)
            T = [next(iter(K))]
            S = [(0., 0., 0)]
            M = -1  # bits of the items still to come
            for i in T:  # grows as rivals turn up
                x, w = K.pop(i)
                n = 0
                M ^= 1 << i
                for j in N[i]:
                    if j in K:
                        n |= 1 << j
                        if j not in T:
                            T += j,
                S += [(a + x, c + w, m | n) for a, c, m in S if not m >> i & 1]
                if len(S) > 20:
                    # of sets that rule out the same later items, none may trail the best by the limit
                    P = {}
                    S = [s for s in sorted(S, reverse=True) if s[0] >= P.setdefault(s[2] & M, s[0]) - g]
                    assert len(S) < 999
            x, w, _ = max(S)
            u += x
            b += w
            S = [(x - a, c - w) for a, c, _ in S if c != w and x - a <= g]
            if S:
                t = min([a / abs(c) for a, c in S])
            for a, c in S:
                A += (t, i, a, c),
        if H and abs(b) > 4 * h * (l > 0):
            # The ideal set is far from the capacity: the price is off. Take the slope between the
            # two nearest sets known on either side.
            w = b + C
            v = round(u + l * b)
            if b > 0:
                F = w
                E = v
            else:
                X = w
                Y = v
            t = (E - Y) / (F - X)
            if 0 < t != l:
                return solve(C, I, N, t, X, Y, F, E, H - 1)
        A.sort()
        # the empty set, the ideal set and every single change that fit are first answers; values
        # are whole numbers, so a better set loses at least one less (.99 leaves room for rounding)
        z = min([z, u] + [a - l * (b + c) for _, i, a, c in A + [(0, 0, 0, 0)] if b + c <= 0])
        e = min(g, z - .99)
        S = [(0., b)]
        R = p = []
        for t, i, x, w in A:
            if x <= e:
                if t > l:
                    t = l  # unused capacity costs no more than the price
                if i != p:
                    S = [s for s in S + R if s[0] + t * abs(s[1]) <= e]
                    if not S:
                        break
                    assert len(S) < 999
                    R = []
                    p = i
                for a, c in S:
                    a += x
                    c += w
                    if c <= 0 and a - l * c < z:
                        z = a - l * c
                        e = min(e, z - .99)
                    if a + t * abs(c) <= e:
                        R.append((a, c))
        if z < g + .9:
            return round(u - z)
        g = min(4 * g, z)


name = os.listdir('/input')[0]
# one stream of numbers, read as whole numbers or as floats, whichever is needed next
numbers = iter(open('/input/' + name, 'rb').read().split())
whole = map(int, numbers)
real = map(float, numbers)
out = ''
next(whole)
for n, cap, m in zip(whole, real, whole):
    items = [(v / w, w, v, i) for i, w, v in zip(range(n), real, real) if w <= cap]
    rivals = {}
    for _, a, b in zip(range(m), whole, whole):
        rivals.setdefault(a, []).append(b)
        rivals.setdefault(b, []).append(a)
    items.sort(reverse=True)
    try:
        out += f'{solve(cap, items, rivals)}\n'
    except AssertionError:
        exec(open(__file__[:-7] + 'hard.py').read())
        out += f'{hard(cap, items, rivals)}\n'
open('/output/' + name[:-2] + 'out', 'w').write(out)
os._exit(0)
