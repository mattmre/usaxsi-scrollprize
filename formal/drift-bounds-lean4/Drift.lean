import Mathlib.Topology.MetricSpace.Pseudo.Defs
import Mathlib.Data.Finset.Lattice.Fold
import Mathlib.Basic.Real.Basic
import Mathlib.Tactic.Linarith

/- Pointwise limits of correction from bounded-error drift observations.
   No imaging, text, chemical or anatomical premise is implicit in this file. -/
noncomputable section
namespace Drift

variable {X I : Type*} [PseudoMetricSpace X]

abbrev GroupOfPins (I : Type*) := {s : Finset I // s.Nonempty}

def Fits (p : I → X) (z : I → ℝ) (k e : ℝ) (s : Finset I) (f : X → ℝ) : Prop :=
  (∀ x y, f x - f y ≤ k * dist x y) ∧ ∀ i ∈ s, |f (p i) - z i| ≤ e

def Compatible (p : I → X) (z : I → ℝ) (k e : ℝ) (s : Finset I) : Prop :=
  ∀ i ∈ s, ∀ j ∈ s, z i - z j ≤ 2 * e + k * dist (p i) (p j)

def below (p : I → X) (z : I → ℝ) (k e : ℝ) (s : GroupOfPins I) (x : X) : ℝ :=
  s.val.sup' s.property (fun i => z i - e - k * dist (p i) x)

def above (p : I → X) (z : I → ℝ) (k e : ℝ) (s : GroupOfPins I) (x : X) : ℝ :=
  -below p (fun i => -z i) k e s x

variable {p : I → X} {z : I → ℝ} {k e : ℝ} {s : GroupOfPins I} {f : X → ℝ}

theorem compatible_of_fit {t : Finset I} (h : Fits p z k e t f) :
    Compatible p z k e t := by
  intro i hi j hj
  linarith only [(abs_le.mp (h.2 i hi)).1, (abs_le.mp (h.2 j hj)).2, h.1 (p i) (p j)]

theorem below_fits (hk : 0 ≤ k) (h : Compatible p z k e s.val) :
    Fits p z k e s.val (below p z k e s) := by
  constructor
  · intro x y
    rw [sub_le_iff_le_add]
    apply Finset.sup'_le
    intro i hi
    have hl : z i - e - k * dist (p i) y ≤ below p z k e s y :=
      Finset.le_sup' (fun j => z j - e - k * dist (p j) y) hi
    have ht := mul_le_mul_of_nonneg_left (dist_triangle (p i) x y) hk
    rw [mul_add] at ht
    linarith only [hl, ht]
  · intro i hi
    apply abs_le.mpr
    constructor
    · have h0 : z i - e - k * dist (p i) (p i) ≤ below p z k e s (p i) :=
        Finset.le_sup' (fun j => z j - e - k * dist (p j) (p i)) hi
      rw [dist_self, mul_zero] at h0
      linarith only [h0]
    · rw [sub_le_iff_le_add]
      apply Finset.sup'_le
      intro j hj
      linarith only [h j hj i hi]

theorem neg_fit {t : Finset I} (h : Fits p z k e t f) :
    Fits p (fun i => -z i) k e t (fun x => -f x) := by
  constructor
  · intro x y
    have hxy := h.1 y x
    rw [dist_comm] at hxy
    linarith only [hxy]
  · intro i hi
    simpa only [neg_sub_neg, abs_sub_comm (z i) (f (p i))] using h.2 i hi

theorem above_fits (hk : 0 ≤ k) (h : Compatible p z k e s.val) :
    Fits p z k e s.val (above p z k e s) := by
  have hn := compatible_of_fit (neg_fit (below_fits (s := s) hk h))
  have h2 := neg_fit (below_fits (s := s) hk hn)
  unfold above
  simpa only [neg_neg] using h2

theorem fits_iff (hk : 0 ≤ k) :
    (∃ g, Fits p z k e s.val g) ↔ Compatible p z k e s.val :=
  ⟨fun ⟨_, hg⟩ => compatible_of_fit hg, fun h => ⟨_, below_fits (s := s) hk h⟩⟩

theorem below_le (h : Fits p z k e s.val f) (x : X) :
    below p z k e s x ≤ f x := by
  apply Finset.sup'_le
  intro i hi
  linarith only [(abs_le.mp (h.2 i hi)).1, h.1 (p i) x]

theorem le_above (h : Fits p z k e s.val f) (x : X) :
    f x ≤ above p z k e s x := by
  exact le_neg.mpr (below_le (s := s) (neg_fit h) x)

/-- All pair conflicts must touch the omitted pin. -/
theorem drop_iff [DecidableEq I] (t : Finset I) (a : I) :
    Compatible p z k e (t.erase a) ↔
      ∀ i ∈ t, ∀ j ∈ t, 2 * e + k * dist (p i) (p j) < z i - z j → i = a ∨ j = a := by
  constructor
  · intro h i hi j hj hbad
    by_cases hia : i = a
    · exact Or.inl hia
    by_cases hja : j = a
    · exact Or.inr hja
    exact False.elim (not_lt_of_ge (h i (Finset.mem_erase.mpr ⟨hia, hi⟩)
      j (Finset.mem_erase.mpr ⟨hja, hj⟩)) hbad)
  · intro h i hi j hj
    obtain ⟨hia, hit⟩ := Finset.mem_erase.mp hi
    obtain ⟨hja, hjt⟩ := Finset.mem_erase.mp hj
    exact le_of_not_gt (fun bad => (h i hit j hjt bad).elim hia hja)

/-- A family of compatible nonempty sets of retained readings. -/
def Possible (p : I → X) (z : I → ℝ) (k e : ℝ) (A : Finset (GroupOfPins I)) (x : X) : Set ℝ :=
  {v | ∃ t ∈ A, ∃ g, Fits p z k e t.val g ∧ g x = v}

variable {A : Finset (GroupOfPins I)}
variable (ha : A.Nonempty)

def lowest (p : I → X) (z : I → ℝ) (k e : ℝ) (x : X) (h : A.Nonempty) : ℝ :=
  A.inf' h (fun t => below p z k e t x)

def highest (p : I → X) (z : I → ℝ) (k e : ℝ) (x : X) (h : A.Nonempty) : ℝ :=
  A.sup' h (fun t => above p z k e t x)

theorem lowest_exact (hk : 0 ≤ k) (hc : ∀ t ∈ A, Compatible p z k e t.val) (x : X) :
    IsLeast (Possible p z k e A x) (lowest p z k e x ha) := by
  constructor
  · obtain ⟨t, ht, eq⟩ := Finset.exists_mem_eq_inf' ha (fun u => below p z k e u x)
    exact ⟨t, ht, _, below_fits (s := t) hk (hc t ht), eq.symm⟩
  · rintro v ⟨t, ht, g, hg, rfl⟩
    exact le_trans (Finset.inf'_le (fun u => below p z k e u x) ht) (below_le (s := t) hg x)

theorem highest_exact (hk : 0 ≤ k) (hc : ∀ t ∈ A, Compatible p z k e t.val) (x : X) :
    IsGreatest (Possible p z k e A x) (highest p z k e x ha) := by
  constructor
  · obtain ⟨t, ht, eq⟩ := Finset.exists_mem_eq_sup' ha (fun u => above p z k e u x)
    exact ⟨t, ht, _, above_fits (s := t) hk (hc t ht), eq.symm⟩
  · rintro v ⟨t, ht, g, hg, rfl⟩
    exact le_trans (le_above (s := t) hg x) (Finset.le_sup' (fun u => above p z k e u x) ht)

/-- Every admissible value has an error at most half the diameter under midpoint correction. -/
theorem midpoint (hk : 0 ≤ k) (hc : ∀ t ∈ A, Compatible p z k e t.val) (x : X) :
    ∀ v ∈ Possible p z k e A x,
      |v - (lowest p z k e x ha + highest p z k e x ha) / 2| ≤
      (highest p z k e x ha - lowest p z k e x ha) / 2 := by
  intro v hv
  have a := (lowest_exact ha hk hc x).2 hv
  have b := (highest_exact ha hk hc x).2 hv
  apply abs_le.mpr
  constructor <;> linarith only [a, b]

/-- Tight criterion for any fixed pointwise correction to have the desired worst-case error. -/
theorem minimax (hk : 0 ≤ k) (hc : ∀ t ∈ A, Compatible p z k e t.val) (x : X) (r : ℝ) :
    (∃ w : ℝ, ∀ v ∈ Possible p z k e A x, |v - w| ≤ r) ↔
      highest p z k e x ha - lowest p z k e x ha ≤ 2 * r := by
  constructor
  · rintro ⟨w, hw⟩
    have a := (abs_le.mp (hw _ (lowest_exact ha hk hc x).1)).1
    have b := (abs_le.mp (hw _ (highest_exact ha hk hc x).1)).2
    linarith only [a, b]
  · intro h
    refine ⟨(lowest p z k e x ha + highest p z k e x ha) / 2, ?_⟩
    intro v hv
    exact le_trans (midpoint ha hk hc x v hv) (by linarith only [h])


/- Enumerate exactly the compatible sets left after deleting one reading.
    A chart with no corrupt reading also satisfies a one-deletion model. -/
section One
variable [DecidableEq I]
variable (t : Finset I) (hs : ∀ a : I, (t.erase a).Nonempty)

def retain (p : I → X) (z : I → ℝ) (k e : ℝ) (u : Finset I)
    (h : ∀ a : I, (u.erase a).Nonempty) : Finset (GroupOfPins I) := by
  classical
  exact (u.image (fun a => (⟨u.erase a, h a⟩ : GroupOfPins I))).filter
    fun s => Compatible p z k e s.val

theorem retain_compatible :
    ∀ s ∈ retain p z k e t hs, Compatible p z k e s.val := by
  classical
  intro s hm
  exact (Finset.mem_filter.mp hm).2

theorem omission_values (x : X) (v : ℝ) :
    v ∈ Possible p z k e (retain p z k e t hs) x ↔
      ∃ g, (∃ a ∈ t, Fits p z k e (t.erase a) g) ∧ g x = v := by
  classical
  constructor
  · rintro ⟨s, hs0, g, hg, hv⟩
    obtain ⟨a, ha0, rfl⟩ := Finset.mem_image.mp (Finset.mem_filter.mp hs0).1
    exact ⟨g, ⟨a, ha0, hg⟩, hv⟩
  · rintro ⟨g, ⟨a, ha0, hg⟩, hv⟩
    refine ⟨⟨t.erase a, hs a⟩, ?_, g, hg, hv⟩
    exact Finset.mem_filter.mpr ⟨Finset.mem_image.mpr ⟨a, ha0, rfl⟩, compatible_of_fit hg⟩

theorem feasible_omission (hk : 0 ≤ k) :
    (retain p z k e t hs).Nonempty ↔ ∃ g, ∃ a ∈ t, Fits p z k e (t.erase a) g := by
  classical
  constructor
  · rintro ⟨s, hm⟩
    have hc := retain_compatible t hs s hm
    obtain ⟨a, ha0, rfl⟩ := Finset.mem_image.mp (Finset.mem_filter.mp hm).1
    exact ⟨_, a, ha0, below_fits (s := ⟨t.erase a, hs a⟩) hk hc⟩
  · rintro ⟨g, a, ha0, hg⟩
    refine ⟨⟨t.erase a, hs a⟩, ?_⟩
    exact Finset.mem_filter.mpr ⟨Finset.mem_image.mpr ⟨a, ha0, rfl⟩, compatible_of_fit hg⟩

/-- No estimator of a single target from the given observations can guarantee
    tolerance r when the global compatible diameter exceeds twice r. -/
theorem one_bad_pin (hk : 0 ≤ k) (ok : (retain p z k e t hs).Nonempty) (x : X) (r : ℝ) :
    (∃ w : ℝ, ∀ g, (∃ a ∈ t, Fits p z k e (t.erase a) g) → |g x - w| ≤ r) ↔
      highest p z k e x ok - lowest p z k e x ok ≤ 2 * r := by
  rw [← minimax ok hk (retain_compatible t hs) x r]
  constructor
  · rintro ⟨w, hw⟩
    refine ⟨w, ?_⟩
    intro v hv
    obtain ⟨g, hg, rfl⟩ := (omission_values t hs x v).mp hv
    exact hw g hg
  · rintro ⟨w, hw⟩
    refine ⟨w, ?_⟩
    intro g hg
    exact hw (g x) ((omission_values t hs x (g x)).mpr ⟨g, hg, rfl⟩)
end One

#print axioms compatible_of_fit
#print axioms below_fits
#print axioms neg_fit
#print axioms above_fits
#print axioms fits_iff
#print axioms below_le
#print axioms le_above
#print axioms drop_iff
#print axioms lowest_exact
#print axioms highest_exact
#print axioms midpoint
#print axioms minimax
#print axioms retain_compatible
#print axioms omission_values
#print axioms feasible_omission
#print axioms one_bad_pin
end Drift

