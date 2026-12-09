"""Normalize transactions and retain audit counts for excluded duplicates."""
from services.data_loader import COLLECTION_COLUMNS, parse_amount


def preprocess_collections(collections):
    raw = collections.copy()
    raw["amount"] = raw["amount"].map(parse_amount).astype("int64")
    raw["mode"] = raw["mode"].str.upper()
    # A duplicate has the same normalized rider, shipment, amount, mode and time.
    duplicate_mask = raw.duplicated(subset=COLLECTION_COLUMNS, keep="first")
    duplicates = raw.loc[duplicate_mask].copy()
    clean = raw.loc[~duplicate_mask].copy()
    return raw, clean, duplicates
