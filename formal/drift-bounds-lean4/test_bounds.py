from itertools import product
import unittest
import numpy as np
from interval import bound, median_three, distance


class Check(unittest.TestCase):
    def test_exhaustive(self):
        sites = np.array([[0, 0], [0, 1], [0, 2]])
        all_fields = np.array(list(product(range(-5, 6), repeat=3)))
        fields = all_fields[(np.abs(np.diff(all_fields, axis=1)) <= 1).all(1)]
        # Every feasible field lies in this finite box by distance to a good reading.
        for e, f in product((0, 1), repeat=2):
            for y in product(range(-2, 3), repeat=3):
                ok = fields[(np.abs(fields - y) > e).sum(axis=1) <= f]
                a = bound(sites, y, sites, error=e, slope=1, faults=f)
                if len(ok):
                    self.assertEqual(a.status, "bounded")
                    np.testing.assert_array_equal(a.lower, ok.min(axis=0))
                    np.testing.assert_array_equal(a.upper, ok.max(axis=0))
                else:
                    self.assertEqual(a.status, "inconsistent")

    def test_direct(self):
        rng = np.random.default_rng(6409)
        domain = np.indices((6, 8)).reshape(2, -1).T
        for idx in range(400):
            count = int(rng.integers(2, 15))
            p = domain[rng.permutation(len(domain))[:count]]
            k, e = map(int, rng.integers(0, 7, 2))
            y = rng.integers(-e, e + 1, size=count) + p.max(axis=1) * k
            y[: idx % 3] += rng.integers(-20, 21, size=idx % 3)
            f = idx % 2
            ans = bound(p, y, domain, error=e, slope=k, faults=f)
            lowers, uppers = [], []
            for omit in range(count) if f else (-1,):
                select = np.arange(count) != omit
                D = np.abs(domain[:, None] - p[None, select]).max(axis=2)
                low = (y[select] - e - k * D).max(axis=1)
                high = (y[select] + e + k * D).min(axis=1)
                if np.all(low <= high):
                    lowers.append(low)
                    uppers.append(high)
            if not lowers:
                self.assertEqual(ans.status, "inconsistent")
            else:
                np.testing.assert_array_equal(ans.lower, np.min(lowers, axis=0))
                np.testing.assert_array_equal(ans.upper, np.max(uppers, axis=0))
                order = rng.permutation(count)
                alt = bound(p[order], y[order], domain, error=e, slope=k, faults=f)
                np.testing.assert_array_equal(alt.lower, ans.lower)
                np.testing.assert_array_equal(alt.upper, ans.upper)

    def test_tie_and_disjoint(self):
        p = np.array([[0, 0], [0, 1]])
        result = bound(p, [-3, 3], p, error=0, slope=0, faults=1)
        self.assertEqual(result.admissible_omissions, (0, 1))
        self.assertEqual(result.select(3)[1].sum(), 2)
        self.assertEqual(result.select(2)[1].sum(), 0)
        # The interior of the hull need not be admissible.
        self.assertTrue((result.select(3)[0] == 0).all())
        p = np.array([[0, 0], [0, 2], [0, 4]])
        r = bound(p, [10, 77, 6], p, error=0, slope=1, faults=1)
        self.assertEqual(r.admissible_omissions, (1,))
        np.testing.assert_array_equal(r.lower, [10, 8, 6])
        np.testing.assert_array_equal(r.lower, r.upper)

    def test_inconsistent_or_unbounded(self):
        p = np.array([[0, 0], [0, 1], [0, 2]])
        self.assertEqual(bound(p, [0, 3, 7], p, error=0, slope=1, faults=1).status, "inconsistent")
        for n in [0, 1]:
            r = bound(p[:n], np.zeros(n, int), p, error=0, slope=1, faults=1)
            self.assertEqual(r.status, "unbounded")
            self.assertEqual(r.select(1), (None, None))

    def test_bad_inputs(self):
        p = np.array([[0, 0], [0, 1], [0, 2]])
        for q, y, k, f in (
            (p, [0, 1, 0], 1, 2),
            (p, [0.0, 1.0, 2.0], 1, 0),
            (p, [0, 1, 2], -1, 0),
            (p, [0, 1, 2], 2**60, 0),
            (p[[0, 1, 0]], [1, 2, 3], 1, 1),
            (p, [0, 1], 1, 0),
        ):
            with self.assertRaises(ValueError):
                bound(q, y, p, error=0, slope=k, faults=f)

    def test_median(self):
        p = np.array([[0, 0], [0, 1], [0, 2], [0, 4]])
        y = np.array([0, 100, 2, 4])
        v, mask = median_three(p, y, p, error=0, slope=1, tolerance=2)
        self.assertEqual(mask.tolist(), [True, True, True, False])
        self.assertTrue((np.abs(v[mask] - p[mask, 1]) <= 2).all())
        v1, mask1 = median_three(p[::-1], y[::-1], p, error=0, slope=1, tolerance=2)
        np.testing.assert_array_equal(v1, v)
        np.testing.assert_array_equal(mask1, mask)

    def test_unseen_tent(self):
        p = np.array([[0, 0], [0, 4], [4, 0], [4, 4]])
        center = np.array([[2, 2]])
        # Two opposite signed cones through all the same observations.
        r = bound(p, [0] * 4, center, error=0, slope=2, faults=1)
        self.assertEqual(r.lower.item(), -4)
        self.assertEqual(r.upper.item(), 4)
        self.assertFalse(r.select(3)[1].item())
        np.testing.assert_array_equal(distance(center, p), np.full((1, 4), 2))


if __name__ == "__main__":
    unittest.main()
