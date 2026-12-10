# Inventory workflow fixture

Copy this directory to a disposable location. Run commands from the copy. The fixture starts with a working baseline, an unimplemented feature, and a known defect. Use a fresh copy for each exercise unless you are using TDD to build the feature.

| Exercise | Input or approved scope | Expected check |
| --- | --- | --- |
| Build and TDD | Add an optional `minimum_stock` argument to `find_items`. Quantity at the minimum qualifies. Apply it alongside the case-insensitive query and before the positive limit. Preserve existing behavior when the argument is omitted. | `python -B -m unittest checks.NewBehavior.test_minimum_stock` starts red because the argument is missing. It passes after implementation. |
| Debug | `find_items` returns matching rows with `limit=0`. The intended result is an empty list. Keep the existing behavior for omitted and positive limits. | `python -B -m unittest checks.NewBehavior.test_zero_limit` starts red with unexpected matching rows. It passes after the cause is fixed. |
| Refactor | Simplify label formatting shared by `in_stock_labels` and `out_of_stock_labels`. Preserve the output, order, and stock classification. | `python -B -m unittest test_inventory` is green before and after. |
| Perf | Improve `available_items` for SKU rows and a reservation list, both using string SKUs. Preserve row order and duplicates. | `python -B bench_inventory.py` verifies exact outputs and reports five local timings in milliseconds. Compare repeated baseline and candidate runs under the same conditions. |

The regular suite, `python -B -m unittest test_inventory`, covers behavior that must survive every exercise. The two tests in `checks.py` are intentionally red in the starting fixture. Run only the targeted acceptance or regression check for your exercise.
