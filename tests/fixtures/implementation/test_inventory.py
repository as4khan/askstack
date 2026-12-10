import unittest

from inventory import available_items, find_items, in_stock_labels, out_of_stock_labels


ROWS = [("Pen", 0), ("PEN-BLUE", 2), ("Pencil", 3), ("Pad", 1)]


class CurrentBehavior(unittest.TestCase):
    def test_query_matches_case_insensitively_in_input_order(self):
        self.assertEqual(find_items(ROWS, query="pen"), ROWS[:3])
        self.assertEqual(find_items(ROWS, query="paper"), [])

    def test_limit_caps_matching_rows(self):
        self.assertEqual(find_items(ROWS, query="pen", limit=2), ROWS[:2])

    def test_labels_keep_format_order_and_stock_classification(self):
        rows = [*ROWS, ("Damaged", -1)]
        self.assertEqual(in_stock_labels(rows), ["PEN-BLUE: 2", "Pencil: 3", "Pad: 1"])
        self.assertEqual(out_of_stock_labels(rows), ["Pen: 0"])

    def test_reservations_preserve_unreserved_rows_including_duplicates(self):
        self.assertEqual(available_items(ROWS + [ROWS[0]], ["Pad", "Pencil"]), [*ROWS[:2], ROWS[0]])
