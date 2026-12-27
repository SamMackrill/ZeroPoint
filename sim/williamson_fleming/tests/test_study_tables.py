import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from sim.williamson_fleming import study_tables as st


class StudyTableTests(unittest.TestCase):
    def test_numbers_are_written_as_the_lab_writes_them(self):
        self.assertEqual([st.number(x, 2) for x in (.125, -.125, -.001, 0, 12)], ["0.13", "−0.13", "0.00", "0.00", "12.00"])
        self.assertEqual([st.percent(.975), st.percent(.99945, 1)], ["98%", "99.9%"])

    def test_every_table_matches_its_recordings(self):
        _, wrong = st.compare(st.STUDY.read_text(encoding="utf-8"))
        self.assertEqual(wrong, [], "Run python -m sim.williamson_fleming.study_tables --write, then read the text round each table again")

    def test_a_changed_cell_is_found_and_put_right(self):
        text = st.STUDY.read_text(encoding="utf-8")
        row = next(s for s in text.split("\n") if s.startswith("| Shape made for 2% of c |"))
        mended, wrong = st.compare(text.replace(row, row.replace("0.890", "0.980")))
        self.assertEqual([(old, new) for _, old, new in wrong], [(row.replace("0.890", "0.980"), row)])
        self.assertEqual(mended, text)

    def test_runs_from_another_solver_are_refused(self):
        with tempfile.TemporaryDirectory() as d, patch.object(st.fr, "ROOT", Path(d)):
            (Path(d)/"output").mkdir()
            for solver in (st.SOLVER, st.SOLVER-1):
                (Path(d)/"output"/"some.json").write_text(json.dumps(dict(runs=dict(one=dict(solver=solver)))), encoding="utf-8")
                if solver == st.SOLVER:
                    self.assertEqual(list(st.runs("some")["runs"]), ["one"])
                else:
                    with self.assertRaisesRegex(ValueError, "another solver: one"):
                        st.runs("some")

    def test_a_missing_row_is_refused(self):
        text = st.STUDY.read_text(encoding="utf-8")
        row = next(s for s in text.split("\n") if s.startswith("| Shape made for 2% of c |"))
        with self.assertRaises(ValueError):
            st.compare(text.replace(row+"\n", ""))

    def test_rows_in_another_order_are_refused(self):
        lines = st.STUDY.read_text(encoding="utf-8").split("\n")
        i = next(i for i, s in enumerate(lines) if s.startswith("| Shape made for 2% of c |"))
        lines[i], lines[i+1] = lines[i+1], lines[i]
        with self.assertRaisesRegex(ValueError, "another order"):
            st.compare("\n".join(lines))

    def test_a_missing_or_extra_cell_is_refused(self):
        text = st.STUDY.read_text(encoding="utf-8")
        row = next(s for s in text.split("\n") if s.startswith("| Shape made for 2% of c |"))
        for changed in (row.rsplit("|", 2)[0]+"|", row+" more |"):
            with self.assertRaisesRegex(ValueError, "cells where its table has"):
                st.compare(text.replace(row, changed))


if __name__ == "__main__":
    unittest.main()
