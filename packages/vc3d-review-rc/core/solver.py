"""Blind, stateless geometry. No filesystem, cache, identity or trial information."""
from dataclasses import dataclass
from functools import lru_cache

import numpy as np


def interp(n, pins):
    return np.column_stack([np.interp(np.arange(n), pins, y) for y in np.eye(len(pins))])


@lru_cache(maxsize=16)
def operators(shape, rows, cols):
    h, w = shape
    eye = np.eye(h*w).reshape(h, w, -1)
    linear = np.kron(interp(h, rows), interp(w, cols))
    pins = np.arange(h*w).reshape(h,w)[np.ix_(rows,cols)].ravel()
    free = np.setdiff1d(np.arange(h*w), pins)
    if not np.array_equal(linear[pins], np.eye(len(pins))):
        raise ValueError("landmarks out of order")

    def gram(x):
        d = x.reshape(-1,h*w)
        return d.T @ d

    mem = .02 * (gram(np.diff(eye, axis=0)) + gram(np.diff(eye, axis=1)))
    hess = (gram(np.diff(eye, n=2, axis=0)) + gram(np.diff(eye, n=2, axis=1))
            + 2*gram(np.diff(np.diff(eye,axis=0),axis=1)) + mem)
    bend = linear.copy()
    bend[free] = np.linalg.solve(hess[np.ix_(free, free)],
                                 (mem @ linear)[free] - hess[np.ix_(free, pins)])
    if (np.max(abs((hess @ bend - mem @ linear)[free])) > 1e-10
            or not np.array_equal(bend[pins], np.eye(len(pins)))
            or np.max(abs(bend.sum(axis=1) - 1)) > 1e-10):
        raise ArithmeticError("inconsistent bending solution")
    rc = np.indices(shape).reshape(2,-1).T
    distances = ((rc[:,None]-rc[pins])**2).sum(-1)
    nearest = np.eye(len(pins))[distances.argmin(1)]
    for m in (nearest, linear, bend):
        m.flags.writeable = False
    return {"order":nearest, "linear":linear, "bend":bend}


def fit(shape, rows, cols, anchors):
    """Batch of independent windows, two named tracks per pin. No interior data."""
    if (anchors.ndim != 4 or anchors.shape[1:] != (len(rows)*len(cols), 2, 3)
            or anchors.base is not None or not np.isfinite(anchors).all()):
        raise ValueError("expected isolated finite anchor copies")
    if not rows or not cols:
        return {name:None for name in ("order","linear","bend")}
    ops = operators(shape, rows, cols)
    xyz = anchors.reshape(len(anchors), -1, 6)
    return {name:(op @ xyz).reshape(len(xyz),-1,2,3) for name,op in ops.items()}


@dataclass(frozen=True)
class Choice:
    flip: np.ndarray
    rank: np.ndarray
    decided: np.ndarray

    @property
    def issue(self):
        return self.rank <= 1.


def length(x):
    return np.sqrt(np.einsum("...i,...i->...",x,x))


def decide(prediction, indices, offers, absolute):
    """Local assignment. No interaction across a batch or across interior sites."""
    if (offers.ndim != 4 or offers.shape[1:] != (len(indices),2,3)
            or offers.base is not None or not np.isfinite(offers).all()):
        raise ValueError("expected isolated pairs")
    if prediction is None:
        no = np.zeros(offers.shape[:2],bool)
        return Choice(no, np.full(no.shape,np.inf), no)
    expected = prediction[:,indices]
    if expected.shape != offers.shape or not np.isfinite(expected).all():
        raise ValueError("bad prediction")
    u, v = expected[:,:,1]-expected[:,:,0], offers[:,:,1]-offers[:,:,0]
    a, b = length(u), length(v)
    dot = np.einsum("...i,...i->...",u,v)
    flip = dot < 0
    defined = (a > 0) & (b > 0) & (dot != 0)
    cosine = abs(dot)/np.maximum(a*b, 1e-15)
    risk = np.maximum(5./np.maximum(np.minimum(a,b), 1e-15), .55/np.maximum(cosine, 1e-15))
    if absolute:
        assigned = np.where(flip[...,None,None], offers[:,:,::-1], offers)
        risk = np.maximum(risk, length(expected-assigned).max(axis=2)/8.)
    return Choice(flip, np.where(defined,risk,np.inf), defined)
