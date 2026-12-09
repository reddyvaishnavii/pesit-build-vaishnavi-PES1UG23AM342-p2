"""Regression tests for the actual inputs and important business rules."""
from pathlib import Path
import pytest

from services.data_loader import load_data, parse_amount
from services.preprocessing import preprocess_collections
from services.reconciliation import reconcile_shipments
from services.aggregation import aggregate_riders

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def report():
    expected, collections = load_data(ROOT / "data")
    raw, clean, duplicates = preprocess_collections(collections)
    rows = reconcile_shipments(expected, raw, clean, duplicates)
    riders, totals = aggregate_riders(rows)
    return {(r["rider_id"], r["shipment_id"]): r for r in rows}, {r["rider_id"]: r for r in riders}, totals


def test_amount_parsing():
    assert parse_amount("1,250") == 1250
    assert parse_amount("-200") == -200
    with pytest.raises(ValueError):
        parse_amount("1,2")
    with pytest.raises(ValueError):
        parse_amount("not a number")


def test_totals(report):
    _, riders, totals = report
    assert totals == {"expected": 22283, "raw_collected": 25385,
                      "collected": 23285, "difference": 1002,
                      "riders_with_discrepancies": 4, "excluded_duplicates": 1}
    assert {key: (r["expected"], r["collected"], r["difference"]) for key, r in riders.items()} == {
        "R1": (7199, 8449, 1250), "R2": (5447, 5447, 0),
        "R3": (2695, 3046, 351), "R4": (2646, 2047, -599),
        "R5": (4296, 4296, 0),
    }


def test_duplicate(report):
    rows, _, _ = report
    row = rows["R1", "SF3005"]
    assert (row["expected"], row["raw_collected"], row["collected"], row["duplicate_count"]) == (2100, 4200, 2100, 1)
    assert "duplicate" in " ".join(row["reasons"]).lower()


def test_multiple_payments_and_offset(report):
    rows, riders, _ = report
    assert rows["R5", "SF3009"]["collected"] == 598
    assert "Overpayment" in rows["R5", "SF3009"]["reasons"]
    assert riders["R5"]["difference"] == 0
    assert len(riders["R5"]["discrepancies"]) == 2


def test_wrong_rider(report):
    rows, _, _ = report
    actual = rows["R1", "SF3022"]
    assigned = rows["R3", "SF3022"]
    assert (actual["expected"], actual["collected"]) == (0, 1250)
    assert (assigned["expected"], assigned["collected"]) == (299, 0)
    assert "Wrong rider: assigned to R3" in actual["reasons"]
    assert "Missing collection" in assigned["reasons"]
    assert rows["R3", "SF3007"]["collected"] == 799
    assert rows["R3", "SF3007"]["reasons"]  # cross-rider anomaly despite matching amount


def test_unknown_and_negative(report):
    rows, _, _ = report
    assert rows["R3", "SF3999"]["collected"] == 650
    assert "Unknown shipment" in " ".join(rows["R3", "SF3999"]["reasons"])
    assert rows["R4", "SF3007"]["collected"] == -200
    assert "Negative collection" in " ".join(rows["R4", "SF3007"]["reasons"])


def test_missing_underpayment_and_zero_cod(report):
    rows, _, _ = report
    assert rows["R4", "SF3003"]["difference"] == -100
    assert "Underpayment" in rows["R4", "SF3003"]["reasons"]
    assert "Missing collection" in rows["R4", "SF3023"]["reasons"]
    assert rows["R2", "SF3100"]["reasons"] == []


def test_empty_collections():
    expected, collections = load_data(ROOT / "data")
    raw, clean, duplicates = preprocess_collections(collections.iloc[:0])
    rows = reconcile_shipments(expected, raw, clean, duplicates)
    _, totals = aggregate_riders(rows)
    assert totals["expected"] == 22283
    assert totals["collected"] == 0


def test_template(report):
    from jinja2 import Environment, FileSystemLoader, select_autoescape
    _, riders, totals = report
    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=select_autoescape())
    html = env.get_template("index.html").render(riders=list(riders.values()), totals=totals, error=None)
    assert "23,285" in html
    assert "Wrong rider: assigned to R3" in html
    assert "No discrepancies found." in html


def test_flask_route():
    pytest.importorskip("flask")
    from app import app
    response = app.test_client().get("/")
    assert response.status_code == 200
    assert b"23,285" in response.data
    assert b"SF3022" in response.data
