import AotStore

-- Independent proofs about the generated definitions. Do not use the generated
-- fact_law_* attempts: they may contain sorry. The axiom audit below is required.
theorem factWritten (numbers : List (Int × Int)) (slot value : Int) :
    Numeric.get (AotStore.fact numbers slot value) slot = value := by
  by_cases h : value = 0
  · simp [AotStore.fact, Numeric.get, h, AverMap.get_remove]
  · simp [AotStore.fact, Numeric.get, h, AverMap.get_set_self]

theorem factOther (numbers : List (Int × Int)) (slot other value : Int)
    (h : slot ≠ other) :
    Numeric.get (AotStore.fact numbers slot value) other = Numeric.get numbers other := by
  by_cases z : value = 0
  · simp [AotStore.fact, Numeric.get, z, AverMap.get_remove, Ne.symm h]
  · simp [AotStore.fact, Numeric.get, z, AverMap.get_set_ne numbers slot other value h]

#print axioms factWritten
#print axioms factOther
