"""Load and validate the two input files without modifying the source CSVs."""
from pathlib import Path
import re

import pandas as pd

ROOT = Path(__file__).resolve().parents[1] / "data"
EXPECTED_COLUMNS = ["shipment_id", "rider_id", "expected_amount"]
COLLECTION_COLUMNS = ["rider_id", "shipment_id", "amount", "mode", "collected_at"]


def read_csv(path, columns):
    # Keep identifiers and raw amounts as strings until explicitly validated.
    frame = pd.read_csv(path, dtype=str, keep_default_na=False)
    missing = set(columns) - set(frame.columns)
    if missing:
        raise ValueError(f"{path.name}: missing columns {sorted(missing)}")
    frame = frame[columns].copy()
    for column in columns:
        frame[column] = frame[column].str.strip()
        if frame[column].eq("").any():
            raise ValueError(f"{path.name}: blank value in {column}")
    return frame


def parse_amount(value):
    """Accept whole rupees, including signed and comma-formatted values."""
    if not re.fullmatch(r"[+-]?(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)", value):
        raise ValueError(f"Invalid whole-rupee amount: {value!r}")
    return int(value.replace(",", ""))


def load_data(directory=ROOT):
    directory = Path(directory)
    expected = read_csv(directory / "p2_expected_cod.csv", EXPECTED_COLUMNS)
    collections = read_csv(directory / "p2_collections.csv", COLLECTION_COLUMNS)
    expected["expected_amount"] = expected["expected_amount"].map(parse_amount).astype("int64")
    if expected["shipment_id"].duplicated().any():
        raise ValueError("Expected file has duplicate shipment IDs; assignment is ambiguous")
    if expected["expected_amount"].lt(0).any():
        raise ValueError("Expected amounts cannot be negative")
    return expected, collections
