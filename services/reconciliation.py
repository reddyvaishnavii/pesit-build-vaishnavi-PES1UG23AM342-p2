"""Match at (rider, shipment) granularity; retain transaction anomalies."""
import pandas as pd

KEYS = ["rider_id", "shipment_id"]


def reconcile_shipments(expected, raw, clean, duplicates):
    assignment = expected.set_index("shipment_id")["rider_id"].to_dict()
    recorded_riders = clean.groupby("shipment_id")["rider_id"].agg(lambda s: set(s)).to_dict()
    raw_totals = raw.groupby(KEYS, as_index=False).agg(raw_collected=("amount", "sum"))
    collections = clean.groupby(KEYS, as_index=False).agg(
        collected=("amount", "sum"),
        transaction_count=("amount", "size"),
        negative_count=("amount", lambda values: int((values < 0).sum())),
        invalid_mode_count=("mode", lambda values: int((~values.isin(["CASH", "UPI"])).sum())),
    )
    duplicate_counts = duplicates.groupby(KEYS).size().rename("duplicate_count").reset_index()
    # Group first so multiple payments cannot multiply the expected amount.
    merged = expected.merge(collections, on=KEYS, how="outer", validate="one_to_one", indicator=True)
    merged = merged.merge(raw_totals, on=KEYS, how="left", validate="one_to_one")
    merged = merged.merge(duplicate_counts, on=KEYS, how="left", validate="one_to_one")
    numeric = ["expected_amount", "collected", "raw_collected", "transaction_count",
               "negative_count", "invalid_mode_count", "duplicate_count"]
    merged[numeric] = merged[numeric].apply(
        lambda column: pd.to_numeric(column, errors="raise").fillna(0).astype("int64")
    )
    rows = []
    for _, row in merged.iterrows():
        rider, shipment = row["rider_id"], row["shipment_id"]
        due, paid = int(row["expected_amount"]), int(row["collected"])
        assigned = assignment.get(shipment)
        reasons = []
        if row["_merge"] == "right_only":
            if assigned is None:
                reasons.append("Unknown shipment: no expected COD record")
            else:
                reasons.append(f"Wrong rider: assigned to {assigned}")
        else:
            other_riders = sorted(recorded_riders.get(shipment, set()) - {rider})
            if other_riders:
                reasons.append("Also recorded by wrong rider(s): " + ", ".join(other_riders))
            if row["transaction_count"] == 0 and due > 0:
                reasons.append("Missing collection")
            elif paid < due:
                reasons.append("Underpayment")
            elif paid > due:
                reasons.append("Unexpected payment for zero COD" if due == 0 else "Overpayment")
        if row["duplicate_count"]:
            reasons.append(f"Exact duplicate excluded ({int(row['duplicate_count'])} row(s))")
        if row["negative_count"]:
            reasons.append("Negative collection / possible adjustment")
        if row["transaction_count"] > 1:
            reasons.append("Multiple distinct transactions; review")
        if row["invalid_mode_count"]:
            reasons.append("Unrecognized collection mode; review")
        rows.append({
            "rider_id": rider, "shipment_id": shipment, "expected": due,
            "collected": paid, "raw_collected": int(row["raw_collected"]),
            "difference": paid - due, "reasons": reasons,
            "duplicate_count": int(row["duplicate_count"]),
        })
    return sorted(rows, key=lambda row: (row["rider_id"], row["shipment_id"]))
