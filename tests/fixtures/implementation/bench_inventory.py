import json
from statistics import median
from time import perf_counter

from inventory import available_items


def main():
    # Keep fixture construction and correctness checks outside the timed region.
    rows = [(f"sku-{index}", 1) for index in range(3000)]
    reserved = [sku for sku, _ in rows[::2]]
    expected = rows[1::2]
    samples = []
    available_items(rows, reserved)
    for _ in range(5):
        started = perf_counter()
        actual = available_items(rows, reserved)
        samples.append((perf_counter() - started) * 1000)
        if actual != expected:
            raise SystemExit("benchmark output differs from the expected rows")
    print(json.dumps({
        "workload": {"rows": len(rows), "reserved": len(reserved)},
        "available": len(expected),
        "samples_ms": samples,
        "median_ms": median(samples),
        "min_ms": min(samples),
        "max_ms": max(samples),
    }))


if __name__ == "__main__":
    main()
