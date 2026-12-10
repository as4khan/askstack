import unittest

from inventory import find_items
from test_inventory import ROWS


class NewBehavior(unittest.TestCase):
    def test_minimum_stock(self):
        self.assertEqual(
            find_items(ROWS, query="PE", limit=1, minimum_stock=2),
            [("PEN-BLUE", 2)],
        )
        self.assertEqual(find_items(ROWS, query="pad", minimum_stock=2), [])
        self.assertEqual(find_items(ROWS, limit=1, minimum_stock=0), [("Pen", 0)])

    def test_zero_limit(self):
        self.assertEqual(find_items(ROWS, query="pen", limit=0), [],
                         "zero limit should return no matching rows")
