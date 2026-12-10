def find_items(rows, *, query="", limit=None):
    matches = []
    for row in rows:
        if query.casefold() in row[0].casefold():
            matches.append(row)
            if limit and len(matches) == limit:
                break
    return matches


def in_stock_labels(rows):
    return [f"{sku}: {quantity}" for sku, quantity in rows if quantity > 0]


def out_of_stock_labels(rows):
    return [f"{sku}: {quantity}" for sku, quantity in rows if quantity == 0]


def available_items(rows, reserved_skus):
    return [row for row in rows if row[0] not in reserved_skus]
