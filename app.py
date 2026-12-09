"""Local Flask application. Business logic lives in services/."""
from flask import Flask, render_template
import pandas as pd

from services.data_loader import load_data
from services.preprocessing import preprocess_collections
from services.reconciliation import reconcile_shipments
from services.aggregation import aggregate_riders

app = Flask(__name__)


def build_report():
    expected, collections = load_data()
    raw, clean, duplicates = preprocess_collections(collections)
    shipments = reconcile_shipments(expected, raw, clean, duplicates)
    return aggregate_riders(shipments)


@app.route("/")
def index():
    try:
        riders, totals = build_report()
    except (OSError, ValueError, pd.errors.ParserError) as error:
        return render_template("index.html", error=str(error)), 400
    return render_template("index.html", riders=riders, totals=totals, error=None)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5001)
