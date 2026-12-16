"""The translation validator must reject changed equations, defaults and packing."""
import copy
import unittest
from symbolic import validate


SOURCE = """fn guard0(numbers: Map<Int, Int>) -> Bool
    (0 + AotStore.read(numbers, 1, 0, 2)) >= 0

fn update0(numbers: Map<Int, Int>) -> Map<Int, Int>
    v0 = AotStore.clip((Numeric.get(numbers, 0)) + 1, -1)
    v1 = AotStore.clip((0) + 1, -1)
    v2 = AotStore.clip((Numeric.get(numbers, 2)) + 1, 1)
    n0 = Numeric.put({}, 0, v0)
    n1 = AotStore.relative(n0, 1, v1, v0, 2)
    n2 = Numeric.put(n1, 2, v2)
    n2

fn answer0(numbers: Map<Int, Int>) -> List<String>
    AotStore.unique([String.fromInt((0 + Numeric.get(numbers, 0)))])
"""
ROW = {"lines": [[[0, 0, 1]], [[1, 0, 1]], [[2, 0, 1]]], "bounds": [[1, 0, 2]],
       "answers": [[["count", [[["sum", 0], 1]], 0]]],
       "steps": [{"event": 0, "target": 0, "limits": [[">=", [[["sum", 1], 1]], 0]],
                  "adds": [[i, ["word", "1"]] for i in range(3)]}]}
REF = {"events": ["step"], "start": 0, "caps": [-1, -1, 1], "resets": [[1]], "rows": [ROW]}
META = {"events": ["step"], "start": 0, "targets": [1], "guards": [0], "updates": [0], "answers": [0]}


class SymbolicTests(unittest.TestCase):
    def test_correct(self):
        self.assertEqual(validate(REF, META, SOURCE)["numericEquations"], 3)

    def test_mutations(self):
        mutations = [
            ("(0) + 1", "(Numeric.get(numbers, 1)) + 1"),  # omitted reset
            ("(0) + 1", "(0) + 2"),  # wrong gain
            ("2)) + 1, 1)", "2)) + 1, -1)"),  # lost cap
            ("AotStore.read(numbers, 1, 0, 2)", "Numeric.get(numbers, 1)"),
            ("v1, v0, 2)", "v1, 0, 2)"),  # old/literal threshold during packing
            ("Numeric.get(numbers, 0)", "v0"),  # new-state read
            ("numbers, 1, 0, 2)", "numbers, 1, 0, 3)"),  # wrong relative representative
        ]
        for old, new in mutations:
            with self.subTest(old=old):
                self.assertIn(old, SOURCE)
                with self.assertRaises(AssertionError):
                    validate(REF, META, SOURCE.replace(old, new))

    def test_wrong_table(self):
        meta = copy.deepcopy(META)
        meta["targets"] = [0]
        with self.assertRaises(AssertionError):
            validate(REF, meta, SOURCE)


if __name__ == "__main__":
    unittest.main()
