"""Futoshiki Blitz solver.

Reads a batch of Futoshiki puzzles (from /input/<id>.in when present,
otherwise stdin) and writes the solved grids (to /output/<id>.out,
otherwise stdout).

Algorithm: exact constraint propagation + MRV search.
  * Each cell's domain is a bitmask of candidate values.
  * Initial domains exclude row/column givens directly.
  * A work queue drives arc consistency: a singleton value is removed
    from its row/column peers, and each inequality a < b trims a below
    b's maximum and b above a's minimum (full arc consistency for <).
  * After the queue drains, units (rows/columns) whose cells changed
    are scanned for hidden singles and naked pairs; any deduction
    re-enters the queue. Only dirty units are rescanned.
  * Branching picks the minimum-remaining-values cell, ties broken by
    inequality degree, values ascending; domains are copied per branch.
"""

import os
import sys

POP = [bin(i).count("1") for i in range(256)]
STR = [str(i) for i in range(10)]
_cache = {}


def _tables(n):
    t = _cache.get(n)
    if t is None:
        peers = []
        for r in range(n):
            for c in range(n):
                ps = [r * n + cc for cc in range(n) if cc != c]
                ps += [rr * n + c for rr in range(n) if rr != r]
                peers.append(tuple(ps))
        units = []
        for r in range(n):
            units.append(tuple(r * n + c for c in range(n)))
        for c in range(n):
            units.append(tuple(r * n + c for r in range(n)))
        unitbit = [(1 << (i // n)) | (1 << (n + i % n)) for i in range(n * n)]
        t = (peers, units, unitbit)
        _cache[n] = t
    return t


def solve_one(n, givens, ineqs):
    """givens: list of n*n ints (0 = empty); ineqs: list of (a, b), a < b.
    Returns the list of n*n domain masks, all singletons."""
    m = n * n
    full = (1 << n) - 1
    peers, units, unitbit = _tables(n)

    up = [()] * m    # up[i]: cells that must be greater than i
    down = [()] * m  # down[i]: cells that must be smaller than i
    degree = [0] * m
    tmpu = {}
    tmpd = {}
    for a, b in ineqs:
        degree[a] += 1
        degree[b] += 1
        if a in tmpu:
            tmpu[a].append(b)
        else:
            tmpu[a] = [b]
        if b in tmpd:
            tmpd[b].append(a)
        else:
            tmpd[b] = [a]
    for i, lst in tmpu.items():
        up[i] = tuple(lst)
    for i, lst in tmpd.items():
        down[i] = tuple(lst)

    rowmask = [0] * n
    colmask = [0] * n
    for i, g in enumerate(givens):
        if g:
            b = 1 << (g - 1)
            rowmask[i // n] |= b
            colmask[i % n] |= b
    dom = [0] * m
    stack = []
    inq = bytearray(m)
    i = 0
    for r in range(n):
        rm = rowmask[r]
        for c in range(n):
            g = givens[i]
            if g:
                dom[i] = 1 << (g - 1)
            else:
                d = full & ~rm & ~colmask[c]
                dom[i] = d
                if d and d & (d - 1) == 0:
                    inq[i] = 1
                    stack.append(i)
            i += 1
    for a, b in ineqs:
        if not inq[a]:
            inq[a] = 1
            stack.append(a)
        if not inq[b]:
            inq[b] = 1
            stack.append(b)

    def propagate(dom, stack, inq, dirty):
        pop = stack.pop
        push = stack.append
        while True:
            while stack:
                i = pop()
                inq[i] = 0
                d = dom[i]
                if d & (d - 1) == 0:
                    nd = ~d
                    for p in peers[i]:
                        pd = dom[p]
                        if pd & d:
                            pd &= nd
                            if pd == 0:
                                return False
                            dom[p] = pd
                            dirty |= unitbit[p]
                            if not inq[p]:
                                inq[p] = 1
                                push(p)
                ui = up[i]
                if ui:
                    keep = full ^ ((1 << (d & -d).bit_length()) - 1)
                    for j in ui:
                        jd = dom[j]
                        njd = jd & keep
                        if njd != jd:
                            if njd == 0:
                                return False
                            dom[j] = njd
                            dirty |= unitbit[j]
                            if not inq[j]:
                                inq[j] = 1
                                push(j)
                di = down[i]
                if di:
                    keep = (1 << (d.bit_length() - 1)) - 1
                    for j in di:
                        jd = dom[j]
                        njd = jd & keep
                        if njd != jd:
                            if njd == 0:
                                return False
                            dom[j] = njd
                            dirty |= unitbit[j]
                            if not inq[j]:
                                inq[j] = 1
                                push(j)
            if not dirty:
                return True
            # Hidden singles + naked pairs in dirty units only.
            scan = dirty
            dirty = 0
            changed = False
            while scan:
                lb = scan & -scan
                scan ^= lb
                unit = units[lb.bit_length() - 1]
                once = 0
                twice = 0
                assigned = 0
                seen = []
                locked = 0
                locked_masks = []
                for i in unit:
                    d = dom[i]
                    twice |= once & d
                    once |= d
                    if d & (d - 1) == 0:
                        assigned |= d
                    elif POP[d] == 2:
                        if d in seen:
                            if d not in locked_masks:
                                locked_masks.append(d)
                                locked |= d
                        else:
                            seen.append(d)
                if once != full:
                    return False
                hidden = once & ~twice & ~assigned
                while hidden:
                    b = hidden & -hidden
                    hidden ^= b
                    for i in unit:
                        if dom[i] & b:
                            if dom[i] != b:
                                dom[i] = b
                                dirty |= unitbit[i]
                                if not inq[i]:
                                    inq[i] = 1
                                    push(i)
                                changed = True
                            break
                if locked:
                    nl = ~locked
                    for i in unit:
                        d = dom[i]
                        if d not in locked_masks and d & locked:
                            nd = d & nl
                            if nd == 0:
                                return False
                            dom[i] = nd
                            dirty |= unitbit[i]
                            if not inq[i]:
                                inq[i] = 1
                                push(i)
                            changed = True
            if not changed:
                return True

    def search(dom):
        best = -1
        bs = 99
        bdeg = -1
        pop_table = POP
        for i, d in enumerate(dom):
            sz = pop_table[d]
            if 1 < sz < bs or (sz == bs and degree[i] > bdeg):
                best = i
                bs = sz
                bdeg = degree[i]
        if best < 0:
            return dom
        d = dom[best]
        while d:
            b = d & -d
            d ^= b
            nd = dom[:]
            nd[best] = b
            inq = bytearray(m)
            inq[best] = 1
            if propagate(nd, [best], inq, unitbit[best]):
                r = search(nd)
                if r is not None:
                    return r
        return None

    if not propagate(dom, stack, inq, (1 << (2 * n)) - 1):
        return None
    return search(dom)


def solve_batch(data):
    nums = list(map(int, data.split()))
    if not nums:
        return b""
    pos = 1
    out = []
    for _ in range(nums[0]):
        n = nums[pos]
        k = nums[pos + 1]
        pos += 2
        m = n * n
        givens = nums[pos:pos + m]
        pos += m
        ineqs = []
        for _ in range(k):
            r1, c1, r2, c2 = nums[pos:pos + 4]
            pos += 4
            ineqs.append((r1 * n + c1, r2 * n + c2))
        dom = solve_one(n, givens, ineqs)
        for r in range(n):
            base = r * n
            out.append(" ".join([STR[dom[base + c].bit_length()]
                                 for c in range(n)]))
    return ("\n".join(out) + "\n").encode()


def main():
    in_path = None
    try:
        names = os.listdir("/input")
    except OSError:
        names = []
    for name in names:
        if name.endswith(".in"):
            in_path = "/input/" + name
            break
    if in_path is None and names:
        in_path = "/input/" + names[0]
    if in_path is not None:
        with open(in_path, "rb") as f:
            data = f.read()
        result = solve_batch(data)
        base = os.path.basename(in_path)
        base = base[:-3] + ".out" if base.endswith(".in") else base + ".out"
        try:
            with open("/output/" + base, "wb") as f:
                f.write(result)
        except OSError:
            os.makedirs("/output", exist_ok=True)
            with open("/output/" + base, "wb") as f:
                f.write(result)
    else:
        data = sys.stdin.buffer.read()
        if data.strip():
            sys.stdout.buffer.write(solve_batch(data))


if __name__ == "__main__":
    main()
