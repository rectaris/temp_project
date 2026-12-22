# Add validation, category totals and grouped output to the inventory toolkit

The inventory toolkit loads rows and reports them, but nothing validates the rows, and the output is a flat list.
Make the following changes, keeping every behavior the tests already pin:

- `items.load_items(rows)` validates each row and returns a list of dicts holding exactly the keys `name`, `category`, `price` and `quantity`.
  A row that is missing a key, has an empty `name` or `category`, or has a negative or boolean `price` or `quantity` is refused with `ValueError`.
- Add `totals.totals_by_category(items)`, returning a dict that maps each category to the sum of `price * quantity` over its items, with the keys inserted in sorted category order.
- `report.render(items)` groups the items by category in the order of `totals_by_category`: a `## <category>` header line, that category's item lines in their original order (format unchanged), and a `subtotal: <subtotal>` line, then the final `total: <total>` line.
  An empty inventory renders only `total: 0`.
- `export.to_csv(items)` keeps the header and item lines unchanged and appends a final line `TOTAL,,<total>,` carrying the total value in the price column.

Do not change `test_inventory.py`.
