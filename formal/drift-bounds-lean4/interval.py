"""Tight local drift bounds under a supplied spatial Lipschitz and pin error model.

Coordinates are integer (row, column) detector positions. All heights, rates and
tolerances use a single caller-defined integer unit. Missing are removed by the
caller. Do not encode a missing pin as a zero reading.
"""

from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class Envelope:
    status: str
    admissible_omissions: tuple
    lower: np.ndarray | None
    upper: np.ndarray | None

    def select(self, tolerance):
        """Return midpoints (in input units) and tested mask, or no estimate."""
        t = _natural("tolerance", tolerance)
        if self.status != "bounded":
            return None, None
        # Width comparison is exact on integer endpoints. Midpoint units may be half integral.
        lo, hi = self.lower, self.upper
        return (lo + hi) * 0.5, hi - lo <= 2 * t


def _natural(name, x):
    if isinstance(x, (bool, np.bool_)) or not isinstance(x, (int, np.integer)) or x < 0:
        raise ValueError(f"{name} must be a nonnegative integer")
    return int(x)


def _int_array(x):
    x = np.asarray(x)
    if x.dtype.kind not in "iu" or (x.size and (int(x.max()) > 2**52 or int(x.min()) < -(2**52))):
        raise ValueError("finite exact integer array required")
    return x.astype(np.int64, copy=False)


def distance(targets, points):
    return np.maximum(
        np.abs(targets[:, 0, None] - points[None, :, 0]), np.abs(targets[:, 1, None] - points[None, :, 1])
    )


def bound(points, readings, targets, *, error, slope, faults):
    """Exact pointwise extrema for a Chebyshev Lipschitz function with 0 or 1 bad pin.

    Bounds cover all jointly feasible fields. The pointwise midpoint gives a local
    minimax estimate. Pointwise extrema across distinct omissions need not co-occur.
    """
    e, k, f = (_natural(name, x) for name, x in (("error", error), ("slope", slope), ("faults", faults)))
    if f > 1:
        raise ValueError("only zero or one arbitrary error supported")
    p, y, x = map(_int_array, (points, readings, targets))
    if p.ndim != 2 or p.shape[1] != 2 or y.shape != (len(p),) or x.ndim < 2 or x.shape[-1] != 2:
        raise ValueError("expected [n,2], [n] and [...,2]")
    if len(np.unique(p, axis=0)) != len(p):
        raise ValueError("repeated location is not independent")
    if len(p) <= f:
        return Envelope("unbounded", (), None, None)
    sites = x.reshape(-1, 2)
    scale = max(int(np.max(np.abs(a), initial=0)) for a in (sites, p))
    # Ensure exact integer products, differences and half-integer midpoints.
    if int(np.max(np.abs(y))) + e + 2 * scale * k > 2**51 or k > 2**51:
        raise ValueError("arithmetic would exceed precision budget")
    bad = np.abs(y[:, None] - y[None, :]) > (2 * e + k * distance(p, p))
    edges = int(bad.sum()) // 2
    valid = (bad.sum(axis=1) == edges) if f else np.zeros(len(p), dtype=bool)
    if edges and not np.any(valid):
        return Envelope("inconsistent", (), None, None)
    drops = tuple(map(int, np.flatnonzero(valid)))

    def best(score):
        if not drops:
            return score.max(axis=1)
        # The top value can be reduced only by dropping its owner. A tie is harmless.
        top = score.argmax(axis=1)
        v = score[np.arange(len(top)), top].copy()
        score[np.arange(len(top)), top] = np.iinfo(np.int64).min
        return np.where(valid[top], score.max(axis=1), v)

    gap = e + k * distance(sites, p)
    lo = best(y - gap).reshape(x.shape[:-1])
    hi = -best(-y - gap).reshape(x.shape[:-1])
    if np.any(lo > hi):
        raise ArithmeticError("empty hull after feasibility check")
    lo.setflags(write=False)
    hi.setflags(write=False)
    return Envelope("bounded", drops, lo, hi)


def median_three(points, readings, targets, *, error, slope, tolerance):
    """Median on deterministic nearest three with conservative radius."""
    p, y, x = map(_int_array, (points, readings, targets))
    if len(p) < 3:
        raise ValueError("three readings required")
    indices = np.lexsort((p[:, 1], p[:, 0]))
    d = distance(x.reshape(-1, 2), p[indices])
    nn = np.argsort(d, axis=1, kind="stable")[:, :3]
    far = d[np.arange(len(nn)), nn[:, -1]]
    estimate = np.median(y[indices][nn], axis=1)
    shape = x.shape[:-1]
    return estimate.reshape(shape), (error + slope * far <= tolerance).reshape(shape)
