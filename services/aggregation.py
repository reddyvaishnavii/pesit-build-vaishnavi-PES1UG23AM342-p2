"""Build the rider-level report from reconciled shipment rows."""


def aggregate_riders(shipments):
    riders = {}
    for row in shipments:
        rider = riders.setdefault(row["rider_id"], {
            "rider_id": row["rider_id"], "expected": 0, "collected": 0,
            "raw_collected": 0, "difference": 0, "discrepancies": [],
        })
        for field in ("expected", "collected", "raw_collected", "difference"):
            rider[field] += row[field]
        if row["reasons"]:
            rider["discrepancies"].append(row)
    result = sorted(riders.values(), key=lambda rider: rider["rider_id"])
    totals = {field: sum(rider[field] for rider in result)
              for field in ("expected", "collected", "raw_collected", "difference")}
    totals["riders_with_discrepancies"] = sum(bool(rider["discrepancies"]) for rider in result)
    totals["excluded_duplicates"] = sum(row["duplicate_count"] for row in shipments)
    return result, totals
