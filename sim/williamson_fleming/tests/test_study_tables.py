import unittest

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

    def test_a_missing_row_is_refused(self):
        text = st.STUDY.read_text(encoding="utf-8")
        row = next(s for s in text.split("\n") if s.startswith("| Shape made for 2% of c |"))
        with self.assertRaises(ValueError):
            st.compare(text.replace(row+"\n", ""))

    def test_a_missing_or_extra_cell_is_refused(self):
        text = st.STUDY.read_text(encoding="utf-8")
        row = next(s for s in text.split("\n") if s.startswith("| Shape made for 2% of c |"))
        for changed in (row.rsplit("|", 2)[0]+"|", row+" more |"):
            with self.assertRaisesRegex(ValueError, "cells where its table has"):
                st.compare(text.replace(row, changed))


if __name__ == "__main__":
    unittest.main()
