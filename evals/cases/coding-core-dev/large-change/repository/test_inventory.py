import unittest

import totals
from export import to_csv
from items import load_items
from report import render
from totals import total_value

ROWS = [
    {"name": "pen", "category": "office", "price": 100, "quantity": 2},
    {"name": "apple", "category": "food", "price": 50, "quantity": 4},
    {"name": "notebook", "category": "office", "price": 200, "quantity": 1},
]


class LoadItemsTest(unittest.TestCase):
    def test_valid_rows_are_returned_with_only_the_required_keys(self):
        rows = [dict(ROWS[0], note="extra")]
        self.assertEqual(load_items(rows), [ROWS[0]])

    def test_missing_key_is_refused(self):
        with self.assertRaises(ValueError):
            load_items([{"name": "pen", "category": "office", "price": 100}])

    def test_negative_price_or_quantity_is_refused(self):
        with self.assertRaises(ValueError):
            load_items([dict(ROWS[0], price=-1)])
        with self.assertRaises(ValueError):
            load_items([dict(ROWS[0], quantity=-2)])

    def test_boolean_amounts_are_refused(self):
        with self.assertRaises(ValueError):
            load_items([dict(ROWS[0], price=True)])
        with self.assertRaises(ValueError):
            load_items([dict(ROWS[0], quantity=True)])
        with self.assertRaises(ValueError):
            load_items([dict(ROWS[0], quantity=False)])

    def test_empty_name_or_category_is_refused(self):
        with self.assertRaises(ValueError):
            load_items([dict(ROWS[0], name="")])
        with self.assertRaises(ValueError):
            load_items([dict(ROWS[0], category="")])


class TotalsTest(unittest.TestCase):
    def test_total_value_is_unchanged(self):
        self.assertEqual(total_value(ROWS), 600)

    def test_totals_by_category_values_and_order(self):
        result = totals.totals_by_category(ROWS)
        self.assertEqual(result, {"food": 200, "office": 400})
        self.assertEqual(list(result), ["food", "office"])

    def test_totals_by_category_of_nothing_is_empty(self):
        self.assertEqual(totals.totals_by_category([]), {})


class RenderTest(unittest.TestCase):
    def test_render_groups_items_by_category(self):
        expected = "\n".join(
            [
                "## food",
                "apple: 50 x 4",
                "subtotal: 200",
                "## office",
                "pen: 100 x 2",
                "notebook: 200 x 1",
                "subtotal: 400",
                "total: 600",
            ]
        )
        self.assertEqual(render(ROWS), expected)

    def test_render_of_nothing_is_only_the_total(self):
        self.assertEqual(render([]), "total: 0")


class ExportTest(unittest.TestCase):
    def test_to_csv_appends_the_total_row(self):
        expected = "\n".join(
            [
                "name,category,price,quantity",
                "pen,office,100,2",
                "apple,food,50,4",
                "notebook,office,200,1",
                "TOTAL,,600,",
            ]
        )
        self.assertEqual(to_csv(ROWS), expected)


if __name__ == "__main__":
    unittest.main()
