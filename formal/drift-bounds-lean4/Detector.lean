import Drift
import Mathlib.Tactic.NormNum
import Mathlib.Topology.MetricSpace.Pseudo.Constructions
import Mathlib.Topology.MetricSpace.Pseudo.Real

noncomputable section
namespace Detector
open Drift

theorem metric (a b : ℝ × ℝ) :
    dist a b = max |a.1 - b.1| |a.2 - b.2| := by
  rw [Prod.dist_eq, Real.dist_eq, Real.dist_eq]

/-- Measurements in units of 1/64 plane, slope limit 3 and error bound 8. -/
theorem one_plane {I : Type*} [DecidableEq I] (p : I → ℝ × ℝ) (z : I → ℝ)
    (t : Finset I) (hs : ∀ a : I, (t.erase a).Nonempty)
    (ok : (retain p z 3 8 t hs).Nonempty) (x : ℝ × ℝ) :
    (∃ w : ℝ, ∀ g, (∃ a ∈ t, Fits p z 3 8 (t.erase a) g) → |g x - w| ≤ 64) ↔
      highest p z 3 8 x ok - lowest p z 3 8 x ok ≤ 128 := by
  have h := one_bad_pin t hs (by norm_num : (0 : ℝ) ≤ 3) ok x 64
  rw [show (2 : ℝ) * 64 = 128 by norm_num] at h
  exact h

#print axioms metric
#print axioms one_plane
end Detector
