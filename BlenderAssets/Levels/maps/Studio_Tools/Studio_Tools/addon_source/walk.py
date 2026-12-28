"""Where can characters walk on a map? Judged by what the camera sees. Plain numpy, no Blender.
The map is drawn into a grid from the camera's side. Floor that can be seen is walkable, and whatever stands in front of it blocks."""
import math
import numpy as np
from . import shapes

STEP = .25                                                      # steps and curbs up to this height don't block, in meters
HEAD = 1.0                                                      # the wall above a doorway starts at least this high
FLAT = .64                                                      # flat enough to stand on: up to 50 degrees
BODY = .25                                                      # half as wide as a character. Smaller places don't count as floor
GAP = .15                                                       # notches up to twice as wide are closed, so nobody gets stuck
SPECK = .08                                                     # smaller things don't block, in square meters
MOST = 4_000_000                                                # cells of the grid
FLOOR, REST = 0, 1


def scan(shape, a, b, c, most=4_000_000):
    """Every cell whose middle is inside a triangle: (triangle, row, column), a few million at a time."""
    H, W = shape
    lo, hi = np.minimum(np.minimum(a, b), c), np.maximum(np.maximum(a, b), c)
    r0, r1 = (np.clip(np.ceil(q[:, 1] - .5), 0, H).astype(np.int64) for q in (lo, hi))
    rows = np.maximum(r1 - r0, 0)
    work = np.cumsum(rows * np.minimum(hi[:, 0] - lo[:, 0] + 2, W))
    s = 0
    while s < len(rows):
        e = max(s + 1, int(np.searchsorted(work, (work[s - 1] if s else 0) + most)))
        i, row = spread(r0[s:e], rows[s:e])
        i += s
        y = row + .5
        x0, x1 = np.full(len(i), np.inf), np.full(len(i), -np.inf)
        for p, q in ((a, b), (b, c), (c, a)):
            p, q = p[i], q[i]
            on = (p[:, 1] <= y) != (q[:, 1] <= y)
            x = p[:, 0] + (y - p[:, 1]) * (q[:, 0] - p[:, 0]) / np.where(on, q[:, 1] - p[:, 1], 1)
            x0, x1 = np.where(on & (x < x0), x, x0), np.where(on & (x > x1), x, x1)
        got = x1 >= x0
        i, row = i[got], row[got]
        c0, c1 = (np.clip(np.ceil(q[got] - .5), 0, W).astype(np.int64) for q in (x0, x1))
        j, col = spread(c0, np.maximum(c1 - c0, 0))
        yield i[j], row[j], col
        s = e


class Seen:
    """What is in front in every cell: its height, how flat it is, and whether it belongs to the floor."""
    def __init__(self, view, meshes, box, most=MOST):
        """meshes: [(points measured from the anchor, triangles, FLOOR or REST)]. box: (left, top, width, height) of the picture in pixels."""
        l, t, w, h = box
        self.box, self.cell = box, max(1.0, math.sqrt(w * h / most))
        self.shape = H, W = math.ceil(h / self.cell), math.ceil(w / self.cell)
        self.ppm = view.ppm                                        # pixels per meter across, into the picture, and straight up
        self.deep, self.up = (float(np.linalg.norm(q)) * view.ppm * view.stretch for q in (view.up[:2], view.up[2:]))
        self.view = view
        first = np.cumsum([0] + [len(v) for v, _, _ in meshes])
        v = np.concatenate([m[0] for m in meshes])
        tri = np.concatenate([m[1] + n for m, n in zip(meshes, first)])
        role = np.concatenate([np.full(len(m[1]), m[2], np.int8) for m in meshes])
        x, y = view.project(v)
        p, d = np.column_stack([(x - l) / self.cell, (t - y) / self.cell]), v @ view.forward
        a, b, c = (p[tri[:, k]] for k in range(3))
        size = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
        ok = np.abs(size) > 1e-6                                       # the rest is seen exactly from the side
        tri, role, a, b, c, size = tri[ok], role[ok], a[ok], b[ok], c[ok], size[ok]

        def slope(q):
            """A value at the corners -> its value at a, and how it changes per column and per row"""
            q0, u, w = q[tri[:, 0]], q[tri[:, 1]] - q[tri[:, 0]], q[tri[:, 2]] - q[tri[:, 0]]
            return q0, (u * (c[:, 1] - a[:, 1]) - w * (b[:, 1] - a[:, 1])) / size, (w * (b[:, 0] - a[:, 0]) - u * (c[:, 0] - a[:, 0])) / size
        n = np.cross(v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]])
        flat = np.abs(n[:, 2]) / np.maximum(np.linalg.norm(n, axis=1), 1e-12)
        front = np.full(H * W, np.iinfo(np.int64).max)                 # distance and triangle in one number, so the smallest wins
        near, (d0, dx, dy) = d.min() if len(d) else 0, slope(d)
        lo, hi = d[tri].min(1) if len(tri) else d[:0], d[tri].max(1) if len(tri) else d[:0]
        for i, row, col in scan(self.shape, a, b, c):
            e = np.clip(d0[i] + dx[i] * (col + .5 - a[i, 0]) + dy[i] * (row + .5 - a[i, 1]), lo[i], hi[i])
            np.minimum.at(front, row * W + col, (np.rint((e - near) * 1e4).astype(np.int64) << 32) | i)
        hit = np.nonzero(front != np.iinfo(np.int64).max)[0]
        k, (row, col) = (front[hit] & 0xffffffff).astype(np.int64), np.divmod(hit, W)
        z0, zx, zy = slope(v[:, 2])
        zz = v[:, 2][tri]
        self.z, self.flat, self.role = np.full(H * W, np.nan, np.float32), np.zeros(H * W, bool), np.full(H * W, -1, np.int8)
        self.z[hit] = np.clip(z0[k] + zx[k] * (col + .5 - a[k, 0]) + zy[k] * (row + .5 - a[k, 1]), zz.min(1)[k], zz.max(1)[k]) if len(hit) else 0
        self.flat[hit], self.role[hit] = flat[k] >= FLAT, role[k]
        self.z, self.flat, self.role = (q.reshape(H, W) for q in (self.z, self.flat, self.role))

    def meters(self, m, deep=False):
        """Meters -> cells, from side to side or into the picture."""
        return max(1, round(m * (self.deep if deep else self.ppm) / self.cell))

    def area(self, cells):
        """Cells -> square meters of flat floor."""
        return cells * self.cell ** 2 / (self.ppm * max(self.deep, 1e-6))


class Above:
    """The map seen from above, in meters: from side to side, and into the picture. feet: what stands on the floor. floor: where there is floor, hidden or not."""
    def __init__(self, S, standing, everything, level):
        side, into = S.view.right, np.array([-S.view.right[1], S.view.right[0], 0.])

        def turned(meshes):
            return [(np.column_stack([v @ side, v @ into, v[:, 2]]), tri) for v, tri in meshes]

        def heights(v):
            low = max(float(v[:, 2].min()), level)
            return [low + .15, low + .4] if low < level + HEAD else []
        self.S, self.level = S, level
        self.grid, self.feet = shapes.section(turned(standing), heights)
        if self.grid:
            self.floor = np.zeros_like(self.feet)
            for v, tri in turned(everything):
                a, b, c = (v[tri[:, k]] for k in range(3))
                n = np.cross(b - a, c - a)
                on = (np.abs(n[:, 2]) >= FLAT * np.linalg.norm(n, axis=1)) & (np.abs((a + b + c)[:, 2] / 3 - level) <= 2 * STEP)
                for _, row, col in scan(self.floor.shape, *((q[on, :2] - self.grid.at) / self.grid.cell for q in (a, b, c))):
                    self.floor[row, col] = True

    def see(self, m):
        """Something in the picture -> the same, seen from above."""
        S, g = self.S, self.grid
        row = np.floor((S.box[1] - (g.at[1] + (np.arange(g.shape[0]) + .5) * g.cell) * S.deep - self.level * S.up) / S.cell).astype(int)
        col = np.floor(((g.at[0] + (np.arange(g.shape[1]) + .5) * g.cell) * S.ppm - S.box[0]) / S.cell).astype(int)
        return look(m, row, col)

    def show(self, m):
        """Something seen from above -> the same in the picture."""
        S, g, (h, w) = self.S, self.grid, self.S.shape
        return look(m, np.floor(((S.box[1] - (np.arange(h) + .5) * S.cell - self.level * S.up) / S.deep - g.at[1]) / g.cell).astype(int),
                    np.floor(((S.box[0] + (np.arange(w) + .5) * S.cell) / S.ppm - g.at[0]) / g.cell).astype(int))


def look(m, row, col):
    """The cells of a grid for every combination of these rows and columns. Outside of the grid there is nothing."""
    out = np.zeros((len(row), len(col)), bool)
    r, c = (row >= 0) & (row < m.shape[0]), (col >= 0) & (col < m.shape[1])
    out[np.ix_(r, c)] = m[np.ix_(row[r], col[c])]
    return out


def spread(start, count):
    """Counts up from every start: (which one, value)"""
    i = np.repeat(np.arange(len(count)), count)
    return i, np.repeat(start, count) + np.arange(len(i)) - np.repeat(np.cumsum(count) - count, count)


# ---------------------------------------------------------------- areas of a grid
def runs(m):
    """Unbroken runs in every column: (column, lowest cell in the picture, highest cell). Rows count downward."""
    p = np.pad(m, ((1, 1), (0, 0)))
    s, e = np.nonzero((p[1:-1] & ~p[:-2]).T), np.nonzero((p[1:-1] & ~p[2:]).T)
    return s[0], e[1], s[1]


def fill(shape, col, low, high):
    """The cells of some runs."""
    d = np.zeros((shape[0] + 1, shape[1]), np.int32)
    np.add.at(d, (high, col), 1)
    np.add.at(d, (low + 1, col), -1)
    return d.cumsum(0)[:-1] > 0


def label(m, z=None, step=0.0):
    """Connected areas: (a number for every cell, -1 = none; how many numbers). With heights, a jump of more than a step separates them."""
    H, W = m.shape
    up, side = np.zeros_like(m), m[:, 1:] & m[:, :-1]
    up[1:] = m[1:] & m[:-1]
    if z is not None:
        with np.errstate(invalid="ignore"):
            up[1:] &= np.abs(z[1:] - z[:-1]) <= step
            side &= np.abs(z[:, 1:] - z[:, :-1]) <= step
    start = (m & ~up).T.ravel()
    n = int(start.sum())
    if n == 0:
        return np.full((H, W), -1), 0
    ids = np.where(m.T.ravel(), np.cumsum(start) - 1, -1).reshape(W, H).T
    own = np.arange(n)
    pairs = np.unique(ids[:, :-1][side] * n + ids[:, 1:][side])
    a, b = np.divmod(pairs, n)
    while True:
        p, q = own[a], own[b]
        go = p != q
        if not go.any():
            break
        np.minimum.at(own, np.maximum(p[go], q[go]), np.minimum(p[go], q[go]))
        while True:
            new = own[own]
            if (new == own).all():
                break
            own = new
    return np.where(ids >= 0, own[np.maximum(ids, 0)], -1), n


def flood(start, through, most):
    """How far every cell is from the start, where that way began, and the step before. -1 = not reached"""
    H, W = start.shape
    far, own = np.where(start, 0, -1).ravel(), np.where(start, np.arange(H * W).reshape(H, W), -1).ravel()
    last, free = own.copy(), (through & ~start).ravel()
    now = np.nonzero((start & grow(through, 1)).ravel())[0]
    for k in range(1, most + 1):
        right, left, down, up = now % W < W - 1, now % W > 0, now < (H - 1) * W, now >= W
        ways = [(right, 1), (left, -1), (down, W), (up, -W)]
        if k % 2 == 0:                                                 # every second step also goes across
            ways += [(right & down, W + 1), (left & down, W - 1), (right & up, 1 - W), (left & up, -W - 1)]
        by = np.concatenate([now[ok] for ok, _ in ways])
        go = np.concatenate([now[ok] + d for ok, d in ways])
        new = free[go]
        go, first = np.unique(go[new], return_index=True)
        if not len(go):
            break
        by = by[new][first]
        far[go], own[go], last[go], free[go] = k, own[by], by, False
        now = go
    return far.reshape(H, W), own.reshape(H, W), last


def pick(ids, choice):
    """The cells whose area is chosen."""
    return np.where(ids >= 0, choice[np.maximum(ids, 0)], False) if len(choice) else ids >= 0


def grow(m, r):
    """Larger on every side, with cut corners."""
    for k in range(r):
        n = m.copy()
        n[1:] |= m[:-1]
        n[:-1] |= m[1:]
        n[:, 1:] |= m[:, :-1]
        n[:, :-1] |= m[:, 1:]
        if k % 2:
            n[1:, 1:] |= m[:-1, :-1]
            n[1:, :-1] |= m[:-1, 1:]
            n[:-1, 1:] |= m[1:, :-1]
            n[:-1, :-1] |= m[1:, 1:]
        m = n
    return m


def shrink(m, r):
    """Smaller on every side. Nothing continues outside of the picture."""
    return ~grow(np.pad(~m, r, constant_values=True), r)[r:-r, r:-r]


def roomy(m, r):
    """The areas a character fits in."""
    ids, n = label(m)
    choice = np.zeros(n, bool)
    choice[np.unique(ids[shrink(m, r)])] = True
    return pick(ids, choice)


def beside(a, b, z):
    """Cells of a next to cells of b: (row, column in a, how much higher b is)."""
    out = []
    H, W = a.shape
    for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        r, c = np.nonzero(a[max(0, -dr):H - max(0, dr), max(0, -dc):W - max(0, dc)] & b[max(0, dr):H + min(0, dr), max(0, dc):W + min(0, dc)])
        r, c = r + max(0, -dr), c + max(0, -dc)
        out.append((r, c, z[r + dr, c + dc] - z[r, c]))
    return (np.concatenate(q) for q in zip(*out))


def squares(meet, W, size):
    """The rows of a list, sorted by the square of the map they are in."""
    key = meet[:, 3] // W // size * (W // size + 1) + meet[:, 3] % W // size
    order = np.argsort(key, kind="stable")
    return np.split(meet[order], np.nonzero(np.diff(key[order]))[0] + 1) if len(meet) else []


def rooms(one, two, floor, feet, cell):
    """Are these places in different rooms? Rooms are what is left when every doorway is closed. Pillars and other small things don't make a room."""
    ids, _ = label(feet)
    names, at = np.unique(ids[feet], return_inverse=True)
    r, c = np.nonzero(feet)
    size = np.zeros(len(names))
    for q in (r, c):
        lo, hi = np.full(len(names), 1 << 30), np.zeros(len(names), int)
        np.minimum.at(lo, at, q)
        np.maximum.at(hi, at, q)
        size = np.maximum(size, hi - lo + 1)
    inside = floor.copy()
    inside[r, c] = (size * cell < 1.2)[at]
    for door in (2.2, 1.6, 1.1, .8):
        n = round(door / 2 / cell)
        ids, _ = label(shrink(inside, n))
        own = flood(ids >= 0, inside, n + 6)[1].ravel()
        which = []
        for place in (one, two):
            k = own[place.ravel()]
            k = ids.ravel()[k[k >= 0]]
            which.append(int(np.bincount(k).argmax()) if len(k) else -1)
        if min(which) >= 0:
            return which[0] != which[1]
    return True


def around(ids, k, rows, cols):
    """A window around one area: (its place in the grid, the area itself)."""
    r, c = np.nonzero(ids == k)
    at = np.s_[max(0, r.min() - rows):r.max() + rows + 1, max(0, c.min() - cols):c.max() + cols + 1]
    return at, ids[at] == k


def across(m, r):
    """Wider on the left and the right."""
    m = m.copy()
    for _ in range(r):
        n = m.copy()
        n[:, 1:] |= m[:, :-1]
        n[:, :-1] |= m[:, 1:]
        m = n
    return m


def rim(m, stop=None, r=2):
    """The cells just outside of an area, up to anything that stands in between."""
    g = m
    for _ in range(r):
        g = grow(g, 1) if stop is None else grow(g, 1) & ~stop
    return g & ~m


def crossed(p):
    """Does this outline cross itself? Godot can't fill such a shape."""
    a, b = np.asarray(p, float), np.roll(np.asarray(p, float), -1, 0)

    def turn(p, q, r):
        return np.sign((q[..., 0] - p[..., 0]) * (r[..., 1] - p[..., 1]) - (q[..., 1] - p[..., 1]) * (r[..., 0] - p[..., 0]))
    A, B, C, D = a[:, None], b[:, None], a[None], b[None]
    hit = (turn(A, B, C) * turn(A, B, D) <= 0) & (turn(C, D, A) * turn(C, D, B) <= 0)
    n = len(a)
    i, j = np.nonzero(hit)
    gap = (j - i) % n
    return bool(((gap > 1) & (gap < n - 1)).any())


# ---------------------------------------------------------------- the floor
class Plan:
    """What characters can do on this map. ok: the cells where they can stand. floor: is there a floor at all?"""
    def __init__(self, S, standing, everything, edge=True, cut=()):
        """[(points, triangles)] of what isn't floor, and of everything. cut: walls the picture only shows a part of. edge: does the end of the floor stop characters?"""
        self.S, self.edge, self.floor, self.level = S, edge, False, None
        self.seen, self.marked = S.role >= 0, bool((S.role == FLOOR).any())
        self.wall = S.role == REST if self.marked else np.zeros(S.shape, bool)
        self.ok = self.ground()
        if not self.floor:
            return
        self.top = Above(S, standing, everything, self.level)
        stays = self.top.show(self.top.feet) if self.top.grid else np.zeros(S.shape, bool)
        if self.top.grid:                                              # without a Floor row, hills look like something that stands on the floor
            ids, n = label(self.top.feet)
            seen = np.bincount(ids[self.top.see(self.ok) & (ids >= 0)], minlength=n)
            self.top.feet &= ~pick(ids, seen > np.bincount(ids[ids >= 0], minlength=n) * .3)
        self.feet = self.top.show(self.top.feet) if self.top.grid else np.zeros(S.shape, bool)
        self.over = np.zeros(S.shape, bool)                            # walkable, but something else is in front
        self.above()
        self.gaps()
        self.drops()
        gone = Above(S, cut, (), self.level)
        if gone.grid:
            self.ok = self.ok & ~(gone.show(gone.feet) & ~grow(stays, 2))              # only what the picture doesn't show any more
        self.free = self.smooth(self.ok if edge else self.ok | ~self.seen)
        self.ok = self.free & self.seen

    def ground(self):
        """The floor that can be seen."""
        S, z, seen = self.S, self.S.z, self.seen
        ok = seen & S.flat & ~self.wall
        ok |= self.low(seen & ~S.flat & ~self.wall, ok)
        ids, n = label(ok, z, STEP)
        if n == 0:
            return ok
        on = ids >= 0
        count = np.bincount(ids[on], minlength=n)
        height = np.bincount(ids[on], z[on], minlength=n) / np.maximum(count, 1)
        if self.marked:
            choice = count > 0
        else:                                                          # nobody said what the floor is: the lowest of the large flat places
            large = np.nonzero(count >= count.max() * .3)[0]
            main = large[height[large].argmin()]
            choice = (np.abs(height - height[main]) <= STEP) & (S.area(count) >= 2)
            choice[main] = True
        ok = self.clean(pick(ids, choice))
        ok = roomy(ok, S.meters(BODY))                                 # floor behind a window is too small to stand on
        if self.marked and self.wall.any():                            # a carpet among the walls is still floor
            ids, n = label(self.wall & S.flat, z, .1)
            if n:
                r, c, higher = beside(ids >= 0, ok, z)
                k = ids[r, c]
                total, level = np.bincount(k, minlength=n), np.bincount(k, np.abs(higher) <= .1, minlength=n)
                ok |= pick(ids, (total > 0) & (level >= total * .7))
        if ok.any():
            empty, _ = label(np.pad(~seen, 1, constant_values=True))
            holes = (empty >= 0) & (empty != empty[0, 0])
            self.floor = self.marked or ok.sum() > holes.sum()          # walls around nothing: that wasn't the floor, but the top of the walls
            self.level = float(np.median(z[ok & seen]))
        return ok

    def low(self, steep, ok):
        """Steps, pebbles and grass are steep, but not high. Compared with the ground in front of and behind them, so it also works on a slope."""
        S, z, H = self.S, self.S.z, self.S.shape[0]
        col, lo, hi = runs(steep)
        if not len(col):
            return steep
        at = np.column_stack([col * H + hi, col * H + lo + 1]).ravel()

        def over(q, f):
            return f.reduceat(np.r_[q, 0], at)[::2]
        flat = z.T.ravel()
        good = over(flat, np.maximum) - over(flat, np.minimum) <= STEP + 1e-3
        a, b = np.minimum(lo + 1, H - 1), np.maximum(hi - 1, 0)
        ends = ok[a, col] & ok[b, col]
        a, b = z[a, col], z[b, col]
        with np.errstate(invalid="ignore"):
            far = np.maximum(((lo - hi + 2) * S.cell - (b - a) * S.up) / S.deep, 0)
            ends &= np.abs(b - a) <= STEP + .6 * far
        k, row = spread(hi, lo - hi + 1)
        k, row = k[ends[k]], row[ends[k]]
        part = (row - hi[k] + 1) / (lo - hi + 2)[k]
        off = np.zeros(H * len(S.z[0]))
        at_ = col[k] * H + row
        off[at_] = np.abs(flat[at_] - (b[k] + (a[k] - b[k]) * part))
        good |= ends & (over(off, np.maximum) <= STEP + .05)
        return fill(S.shape, col[good], lo[good], hi[good])

    def above(self):
        """The wall above a doorway covers some of the floor behind it, but nobody bumps into it. It has floor on two separate sides.
        A lamp or a tree crown has floor all around it, or on one side only."""
        S, z, ok, H = self.S, self.S.z, self.ok, self.S.shape[0]
        if S.up / S.cell < 12:                                          # straight from above, nobody can see how high a wall starts
            return
        col, lo, hi = runs(self.seen & ~ok)
        keep = (lo < H - 1) & (hi > 0)
        col, lo, hi = col[keep], lo[keep], hi[keep]
        a, b = z[lo + 1, col], z[hi - 1, col]
        with np.errstate(invalid="ignore"):
            high = z[lo, col] - a >= HEAD
            far = np.maximum(((lo - hi + 2) * S.cell - (b - a) * S.up) / S.deep, 0)          # meters between both ends
            through = high & ok[lo + 1, col] & ok[hi - 1, col] & (np.abs(b - a) <= STEP + .3 * far)
        ids, _ = label(fill(S.shape, col[high], lo[high], hi[high]))
        through = fill(S.shape, col[through], lo[through], hi[through])
        if len(col):
            at = np.column_stack([col * H + hi, col * H + lo + 1]).ravel()
            top = np.maximum.reduceat(np.r_[np.nan_to_num(z.T.ravel(), nan=-1e9), -1e9], at)[::2]
            tall = ~high & ~(top - np.nan_to_num(a, nan=self.level) < .8 * HEAD)          # what holds up the wall above, not just a tuft of grass
            tall = fill(S.shape, col[tall], lo[tall], hi[tall])
            tall = across(~across(~tall, S.meters(.05)), S.meters(.05))        # single blades of grass don't hold up a wall
        for k in np.unique(ids[through]):
            at, me = around(ids, k, 3, 3)
            sides = label(rim(me, self.feet[at]) & self.seen[at] & ~tall[at])[0]
            if (np.bincount(sides[sides >= 0], minlength=1) >= S.meters(.3) * 2).sum() >= 2:
                self.over[at] |= me & through[at]
        self.ok = ok | self.over

    def gaps(self):
        """Doorways that the wall itself hides, because it runs toward the camera or because there is more wall above. Seen from above, they are short
        ways from one piece of floor to another. They open when there is no other way nearby."""
        S, T = self.S, self.top
        if not T.grid:
            return
        cell, ok, W = T.grid.cell, T.see(self.ok), T.feet.shape[1]
        high = S.z[self.seen & ~self.ok]
        tall = min(float(high.max()) - self.level, 4) if len(high) else 0
        most = round((max(tall, 0) * S.up / S.deep + 1) / cell)            # as far as walls hide the floor behind them, plus a thick wall
        body = max(1, round(.15 / cell))
        hidden = T.floor & ~ok & ~grow(T.feet, body) & T.see(self.seen)
        r, q = S.meters(GAP) + 1, 2 * math.ceil(GAP * S.ppm / S.deep / cell)
        wide = T.see(grow(shrink(self.ok, r), r) & self.ok)               # places joined by a crack are still separate, because smooth() closes it
        free = hidden | ok & ~wide
        far, own = (x.ravel() for x in flood(wide, free, most + q)[:2])
        meet = []
        for step in (1, W):                                            # where two ways meet that started in different places
            at = np.nonzero((own[:-step] >= 0) & (own[step:] >= 0))[0]
            a, b, length = own[at], own[at + step], far[at] + far[at + step]
            apart = (length > 0) & (length <= most + q) & (np.hypot(a // W - b // W, a % W - b % W) >= .7 * length + .5)
            meet.append(np.column_stack([length, a, b, at])[apart])
        meet = np.concatenate(meet)
        meet = np.concatenate([self.apart(some, wide, round(2.5 / cell)) for some in squares(meet, W, round(2 / cell))] or [meet[:0]])
        order = np.argsort(meet[:, 0], kind="stable")                    # the shortest ways first, one for every square meter
        meet = np.array([q[0] for q in squares(meet[order], W, round(1 / cell))]).reshape(-1, 4)
        found, room = np.zeros(ok.shape, bool), round(2.5 / cell)
        for length, a, b, at in meet[np.argsort(meet[:, 0], kind="stable")].tolist():
            r, c, m = at // W, at % W, room + length // 2
            box = np.s_[max(0, r - m):r + m + 1, max(0, c - m):c + m + 1]
            places = label(wide[box])[0]
            one, two = (places[e // W - box[0].start, e % W - box[1].start] for e in (a, b))
            if one != two and not found[r, c]:                           # no way nearby that can be seen
                found[box] |= self.doorway(places == one, places == two, T.floor[box], T.feet[box], length, cell, (r - box[0].start, c - box[1].start))
        found = T.show(found) & ~self.feet
        self.over |= found & ~self.ok
        self.ok = self.ok | found

    @staticmethod
    def apart(meet, wide, room):
        """Only the ways between places that aren't connected here. All of these ways are close to each other."""
        W = wide.shape[1]
        r, c = meet[:, 3] // W, meet[:, 3] % W
        y, x = max(0, r.min() - room), max(0, c.min() - room)
        places = label(wide[y:r.max() + room + 1, x:c.max() + room + 1])[0]
        ends = []
        for e in (1, 2):
            r, c = meet[:, e] // W - y, meet[:, e] % W - x
            inside = (r >= 0) & (c >= 0) & (r < places.shape[0]) & (c < places.shape[1])
            ends.append(np.where(inside, places[np.where(inside, r, 0), np.where(inside, c, 0)], -1))
        return meet[(ends[0] != ends[1]) & (ends[0] >= 0) & (ends[1] >= 0)]

    @staticmethod
    def doorway(one, two, floor, feet, most, cell, at):
        """The way from one place to another past this point, when there is a wall with a doorway between them."""
        most += round(.5 / cell)
        a, b = (flood(p, floor & ~feet, most) for p in (one, two))
        length = np.where((a[0] >= 0) & (b[0] >= 0) & (np.abs(a[0] - b[0]) <= 1), a[0] + b[0], most + 1)
        r, c = np.ogrid[:one.shape[0], :one.shape[1]]
        length[(r - at[0]) ** 2 + (c - at[1]) ** 2 > (1.5 / cell) ** 2] = most + 1
        length = length.ravel()
        if length.min() > most or not rooms(one, two, floor, feet, cell):
            return np.zeros(one.shape, bool)
        out = np.zeros(one.size, bool)
        for far, _, back in (a, b):                                    # follow the shortest ways back to both places
            p = np.nonzero(length <= length.min() + .35 / cell)[0]
            for _ in range(int(far.ravel()[p].max()) + 1):
                out[p] = True
                p = np.unique(back[p])
        return grow(out.reshape(one.shape), 3) & ~feet

    def drops(self):
        """Edges that are too high to step up or down."""
        z, free = self.S.z, self.ok & ~self.over
        m = np.zeros_like(free)
        with np.errstate(invalid="ignore"):
            q = free[1:] & free[:-1] & (np.abs(z[1:] - z[:-1]) > STEP)
            m[1:] |= q
            m[:-1] |= q
            q = free[:, 1:] & free[:, :-1] & (np.abs(z[:, 1:] - z[:, :-1]) > STEP)
            m[:, 1:] |= q
            m[:, :-1] |= q
        self.ok = self.ok & ~grow(m, 1)

    def clean(self, ok):
        """Without the specks that are too small to matter."""
        ids, n = label(~ok)
        return ok | pick(ids, self.S.area(np.bincount(ids[ids >= 0], minlength=n)) < SPECK) if n else ok

    def smooth(self, free):
        """No specks, no narrow notches, no corners too small to stand in."""
        S, blocked = self.S, ~self.clean(free)
        r = S.meters(GAP)
        p = np.pad(blocked, r + 1, mode="edge")
        blocked |= shrink(grow(p, r), r)[r + 1:-r - 1, r + 1:-r - 1]
        return roomy(~blocked, S.meters(BODY))

    def shapes(self):
        """[(points in pixels from the anchor, y down, 'edge' or 'solid')]"""
        (l, t), cell, out = self.S.box[:2], self.S.cell, []
        for m, inside in ((self.free, "solid"),) if self.edge else ((~self.free, "edge"),):
            loops = [np.asarray(q, float) for q in shapes.trace(m)]
            outer = [((q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]).sum() > 0) for q in loops]
            for q, whole in zip(loops, outer):
                kind = inside if not whole else "edge" if self.edge or any(
                    not o and shapes.inside(h[0] + (h[1] - h[0]) * .01, q) for h, o in zip(loops, outer)) else "solid"
                for far in (max(1.5 / cell, 1.1), .6, 0):                  # a thin shape needs a closer outline
                    p = shapes.simplify(q, far) if far else q
                    p = np.rint(np.column_stack([l + p[:, 0] * cell, p[:, 1] * cell - t])).astype(int)
                    p = p[np.r_[True, (p[1:] != p[:-1]).any(1)]]
                    p = p[:-1] if len(p) > 1 and (p[0] == p[-1]).all() else p
                    if kind == "edge" or len(p) < 3 or not crossed(p):
                        break
                if len(p) > 2:
                    out.append((p.tolist(), kind if kind == "edge" or not crossed(p) else "edge"))
        return out

    def on_picture(self, box, k=1.0):
        """The walkable cells for every pixel of a picture of this area. k: how much the picture is scaled."""
        S, (l, t, w, h) = self.S, box
        col = np.floor(((l + np.arange(w) + .5) / k - S.box[0]) / S.cell).astype(int)
        row = np.floor((S.box[1] - (t - np.arange(h) - .5) / k) / S.cell).astype(int)
        out = np.zeros((h, w), bool)
        r, c = (row >= 0) & (row < S.shape[0]), (col >= 0) & (col < S.shape[1])
        out[np.ix_(r, c)] = self.ok[np.ix_(row[r], col[c])]
        return out
