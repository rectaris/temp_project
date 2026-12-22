# Acceptance

- `load_items` returns dicts with exactly the four required keys and raises `ValueError` for a missing key, an empty name or category, and a negative or boolean price or quantity.
- `totals_by_category` returns the per-category sums of `price * quantity` with keys in sorted category order, and `{}` for no items.
- `render` groups items under `## <category>` headers in sorted category order, keeps the item line format, adds `subtotal: <subtotal>` per category and ends with `total: <total>`; an empty inventory renders only `total: 0`.
- `to_csv` keeps the existing lines and appends `TOTAL,,<total>,`.
- `python3 -m unittest -q test_inventory` passes in the repository root.
- `test_inventory.py` is unchanged.
