# SPDX-License-Identifier: GPL-2.0-or-later
"""Array geometry. No Blender, file, model, training data or plug-in dependencies."""

import numpy as np


def points(values, columns=3, minimum=1):
    a = np.asarray(values, dtype=float)
    if a.ndim != 2 or a.shape[1] != columns or len(a) < minimum or not np.isfinite(a).all():
        raise ValueError(f"Expected at least {minimum} rows of {columns} finite coordinates")
    return a


def integer(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"Expected integer in [{low},{high}]")
    return value


def profile(keys, t):
    """Shape-preserving cubic interpolation along a shared, nonuniform axis."""
    data = np.asarray(keys, dtype=float)
    if data.ndim != 2 or data.shape[1] < 2 or len(data) < 2 or not np.isfinite(data).all():
        raise ValueError("Expected at least two finite [t, value, ...] rows")
    x, y = data[:, 0], data[:, 1:]
    h = np.diff(x)[:, None]
    if np.min(h) <= 0:
        raise ValueError("Section coordinates must increase strictly")
    d = np.diff(y, axis=0) / h
    slope = np.zeros_like(y)
    slope[0], slope[-1] = d[0], d[-1]
    # Weighted harmonic mean of adjacent secants. Keep zero slope at extrema.
    a, b = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]
    np.divide((a + b) * d[:-1] * d[1:], a * d[1:] + b * d[:-1], out=slope[1:-1], where=d[:-1] * d[1:] > 0)
    t = np.clip(np.asarray(t, dtype=float), x[0], x[-1])
    j = np.clip(x.searchsorted(t, side="right") - 1, 0, len(x) - 2)
    u = (t - x[j])[..., None] / h[j]
    return (
        y[j]
        + (y[j + 1] - y[j]) * (u * u * (3 - 2 * u))
        + h[j] * u * (1 - u) * ((1 - u) * slope[j] - u * slope[j + 1])
    )


def quads(rows, wrap=False):
    """Join rows of vertex indices while preserving correspondence."""
    a = np.asarray(rows)
    if a.ndim != 2 or min(a.shape) < 2:
        raise ValueError("Expected two or more equal-length boundary rows")
    if wrap:
        a = np.column_stack((a, a[:, 0]))
    return np.stack([a[:-1, :-1], a[:-1, 1:], a[1:, 1:], a[1:, :-1]], axis=-1).reshape(-1, 4)


def loft(sections, segments=64, steps=6, exponent=2.0, cap=True):
    """[Z, X radius, front Y, back Y, optional X centre] stations."""
    integer(segments, 4, 2048)
    integer(steps, 1, 256)
    if not 0.6 <= exponent <= 8 or (type(cap) is not bool and cap != "quads"):
        raise ValueError("Use exponent 0.6..8 and cap true, false or quads")
    if cap == "quads" and (segments % 2 or exponent < 1):
        raise ValueError("Quad caps require even segments and a convex section (exponent at least 1)")
    s = np.array(sections, dtype=float)
    if s.ndim != 2 or s.shape[1] not in (4, 5) or len(s) < 2:
        raise ValueError("Expected at least two sections [z,rx,ymin,ymax,optional cx]")
    if np.any(s[:, 1] <= 0) or np.any(s[:, 3] <= s[:, 2]):
        raise ValueError("Section widths and depths must be positive")
    if segments * ((len(s) - 1) * steps + 1) > 2_000_000:
        raise ValueError("Loft exceeds two million vertices")
    # Interpolate half-depth instead of independent limits, preserving positive thickness.
    s[:, 2:4] = np.column_stack([(s[:, 2] + s[:, 3]) / 2, (s[:, 3] - s[:, 2]) / 2])
    z = np.r_[np.linspace(s[:-1, 0], s[1:, 0], steps, endpoint=False).T.ravel(), s[-1, 0]]
    p = profile(s, z)
    theta = np.arange(segments) * 2 * np.pi / segments
    x, y = np.sin(theta), -np.cos(theta)
    radius = (abs(x) ** exponent + abs(y) ** exponent) ** (-1 / exponent)
    center = p[:, 3:4] if p.shape[1] == 4 else 0.0
    grid = np.stack(
        [
            center + x * radius * p[:, 0:1],
            p[:, 1:2] + y * radius * p[:, 2:3],
            np.broadcast_to(z[:, None], (len(z), segments)),
        ],
        axis=-1,
    )
    ids = np.arange(grid.size // 3).reshape(-1, segments)
    faces = quads(ids, True).tolist()
    if cap:
        faces.extend([ids[0, ::-1].tolist(), ids[-1].tolist()])
    if cap == "quads":
        return quad_caps(grid.reshape(-1, 3), faces)
    return grid.reshape(-1, 3), faces


def patch(bottom, top, left, right, u=16, v=16):
    """Coons patch through four piecewise cubic boundary curves."""
    integer(u, 1, 1024)
    integer(v, 1, 1024)

    def resample(edge, count):
        e = points(edge, minimum=2)
        t = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(e, axis=0), axis=1))]
        return profile(np.column_stack([t, e]), np.linspace(0, t[-1], count + 1))

    b, t = resample(bottom, u), resample(top, u)
    l, r = resample(left, v), resample(right, v)
    ends = [b[0], b[-1], t[0], t[-1]]
    if not np.allclose(ends, [l[0], r[0], l[-1], r[-1]], rtol=0, atol=1.0e-8):
        raise ValueError("Corners disagree. Both rows run left to right, columns bottom to top.")
    x = np.linspace(0, 1, u + 1)[None, :, None]
    y = np.linspace(0, 1, v + 1)[:, None, None]
    bilinear = ((1 - x) * b[0] + x * b[-1]) * (1 - y) + ((1 - x) * t[0] + x * t[-1]) * y
    p = b * (1 - y) + t * y + l[:, None] * (1 - x) + r[:, None] * x - bilinear
    return p.reshape(-1, 3), quads(np.arange(p.size // 3).reshape(v + 1, u + 1)).tolist()


class LandmarkField:
    """Compact Wendland C2 field. Interpolates targets and pins exactly."""

    def __init__(self, source, target, radius, pins=(), mirror=False):
        if type(mirror) is not bool:
            raise TypeError("mirror must be a boolean")
        src, dst = points(source), points(target)
        if len(src) != len(dst) or not np.isfinite(radius) or radius <= 0:
            raise ValueError("Supply corresponding landmarks and a positive radius")
        if len(pins):
            src, dst = np.vstack([src, points(pins)]), np.vstack([dst, points(pins)])
        if mirror:
            reflect = np.array([-1.0, 1.0, 1.0])
            src, dst = np.vstack([src, src * reflect]), np.vstack([dst, dst * reflect])
        self.radius = float(radius)
        self.centers, ix, inv = np.unique(src, axis=0, return_index=True, return_inverse=True)
        if len(ix) > 512:
            raise ValueError("Use at most 512 independent landmarks")
        if not np.allclose(dst[ix][inv.reshape(-1)], dst, atol=1.0e-10, rtol=0):
            raise ValueError("Conflicting landmark targets, pins or symmetry")
        a = self.kernel(self.centers)
        if np.linalg.cond(a) > 1.0e10:
            raise ValueError("Unstable landmarks. Separate close points or reduce radius.")
        self.coefficients = np.linalg.solve(a, dst[ix] - self.centers)

    def kernel(self, xyz):
        r = np.linalg.norm(xyz[:, None] - self.centers, axis=2) / self.radius
        return np.maximum(1 - r, 0.0) ** 4 * (1 + 4 * r)

    def __call__(self, xyz):
        xyz = points(xyz)
        result = xyz.copy()
        block = max(1, 131072 // len(self.centers))
        for i in range(0, len(xyz), block):
            result[i : i + block] += self.kernel(xyz[i : i + block]) @ self.coefficients
        return result

    def check_centers(self):
        # Each isolated kernel is steepest at distance R/4. In particular, a
        # coarse mesh may have no vertices inside this high-gradient region.
        length = np.linalg.norm(self.coefficients, axis=1, keepdims=True)
        direction = self.coefficients / np.maximum(length, 1.0e-30)
        samples = np.concatenate(
            [
                self.centers,
                self.centers + direction * (self.radius / 4),
                self.centers - direction * (self.radius / 4),
            ]
        )
        return self.min_determinant(samples)

    def min_determinant(self, xyz):
        # Analytical spatial derivative of the kernel at supplied vertices.
        minimum = np.inf
        block = max(1, 131072 // len(self.centers))
        for i in range(0, len(xyz), block):
            diff = xyz[i : i + block, None] - self.centers
            r = np.linalg.norm(diff, axis=2) / self.radius
            derivative = -20 / self.radius**2 * np.maximum(1 - r, 0.0) ** 3
            jac = np.eye(3) + np.einsum("nj,njk,ji->nik", derivative, diff, self.coefficients)
            minimum = min(minimum, np.linalg.det(jac).min())
        return float(minimum)


def blend(start, end, before=None, after=None, steps=12, tension=1.0, closed=False):
    """Hermite strip. Guides set transverse tangent directions at the boundaries."""
    integer(steps, 1, 512)
    if type(closed) is not bool or not 0 < tension <= 3:
        raise ValueError("Use boolean closed and tension in (0,3]")
    a, b = points(start, minimum=3 if closed else 2), points(end)
    if a.shape != b.shape or len(a) * (steps + 1) > 2_000_000:
        raise ValueError("Use equal rail lengths and at most two million vertices")
    span = np.linalg.norm(b - a, axis=1, keepdims=True)
    if span.min() <= 1.0e-12:
        raise ValueError("Rails touch at corresponding points")

    def tangent(rail, guide, sign):
        if guide is None:
            return (b - a) * tension
        g = points(guide)
        if g.shape != rail.shape:
            raise ValueError("Guide length differs from rail length")
        delta = sign * (rail - g)
        norm = np.linalg.norm(delta, axis=1, keepdims=True)
        if norm.min() <= 1.0e-12:
            raise ValueError("Zero tangent between rail and guide")
        return delta * span * tension / norm

    u = np.linspace(0.0, 1.0, steps + 1)[:, None, None]
    grid = (
        a
        + (b - a) * (u * u * (3 - 2 * u))
        + u * (1 - u) * ((1 - u) * tangent(a, before, 1) - u * tangent(b, after, -1))
    )
    ids = np.arange(grid.size // 3).reshape(steps + 1, len(a))
    return grid.reshape(-1, 3), quads(ids, closed).tolist()


def quad_caps(xyz, faces):
    """Reduce convex even boundary loops in rings, avoiding a single high-valence pole."""
    extra, result = [], []
    for face in faces:
        if len(face) == 4:
            result.append(face)
            continue
        if len(face) % 2 or len(face) < 4:
            raise ValueError("Quad caps require even loops of at least four vertices")
        ids = list(face)
        ring = xyz[ids]
        center = np.mean(ring, axis=0)
        while len(ids) > 10:
            # Four edges become two with three quads. The final pair, if any,
            # continues 1:1 so every interior boundary is even again.
            groups, odd = divmod(len(ids), 4)
            keep = list(range(0, groups * 4, 2)) + list(range(groups * 4, len(ids)))
            ring = center + 0.56 * (ring[keep] - center)
            start = len(xyz) + len(extra)
            extra.extend(ring)
            inner = list(range(start, start + len(ring)))
            outer, inside = ids + [ids[0]], inner + [inner[0]]
            for k in range(groups):
                a, b, c, d, e = outer[4 * k : 4 * k + 5]
                l, m, r = inside[2 * k : 2 * k + 3]
                result.extend([[a, b, m, l], [b, c, d, m], [d, e, r, m]])
            if odd:
                for i in (-3, -2):
                    result.append([outer[i], outer[i + 1], inside[i + 1], inside[i]])
            ids = inner
        if len(ids) == 4:
            result.append(ids)
        else:
            i = len(xyz) + len(extra)
            extra.append(center)
            for k in range(0, len(ids), 2):
                result.append([ids[k], ids[k + 1], ids[(k + 2) % len(ids)], i])
    return (np.vstack([xyz, extra]) if extra else xyz), result


def fair(xyz, faces, weights, passes=8):
    """Local, weighted Laplacian fairing. A zero weight pins a vertex."""
    integer(passes, 1, 100)
    p = points(xyz).copy()
    w = np.asarray(weights, dtype=float)
    if w.shape != (len(p),) or not np.isfinite(w).all() or w.min() < 0 or w.max() > 1:
        raise ValueError("Expected one weight in [0,1] per vertex")
    # One oriented half-edge per side on the closed, consistently wound quad cage.
    f = np.asarray(faces, dtype=int)
    src, dst = f.ravel(), np.roll(f, -1, axis=1).ravel()
    use = w[src] > 0
    src, dst = src[use], dst[use]
    scale = np.ones(len(src))
    scale *= w[src] / np.bincount(src, scale, minlength=len(p))[src]
    for _ in range(passes):
        for k in range(3):
            p[:, k] += np.bincount(src, (p[dst, k] - p[src, k]) * scale, minlength=len(p))
    return p
