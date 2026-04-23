from __future__ import annotations

import io
import uuid
from dataclasses import dataclass
from typing import Any

import pandas as pd
from flask import Flask, redirect, render_template, request, url_for

app = Flask(__name__)

# In-memory store for uploaded datasets keyed by token.
DATASETS: dict[str, dict[str, Any]] = {}


@dataclass
class AnalysisResult:
    kpis: dict[str, Any]
    monthly_series: list[dict[str, Any]]
    category_series: list[dict[str, Any]]
    records: list[dict[str, Any]]
    filters: dict[str, list[str]]
    insights: list[str]


def _find_column(df: pd.DataFrame, candidates: list[str]) -> str:
    lowered = {col.lower().strip(): col for col in df.columns}
    for candidate in candidates:
        if candidate in lowered:
            return lowered[candidate]
    raise ValueError(f"Could not find one of these columns: {', '.join(candidates)}")


def analyze_dataframe(df: pd.DataFrame) -> AnalysisResult:
    df = df.copy()

    revenue_col = _find_column(df, ["revenue", "sales", "amount", "total", "total_revenue"])
    order_col = _find_column(df, ["order_id", "order", "invoice_id", "transaction_id"])
    customer_col = _find_column(df, ["customer_id", "customer", "client_id", "user_id"])
    date_col = _find_column(df, ["order_date", "date", "transaction_date", "created_at"])
    category_col = _find_column(df, ["category", "product_category", "segment", "type"])

    df[revenue_col] = pd.to_numeric(df[revenue_col], errors="coerce").fillna(0)
    df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
    df = df.dropna(subset=[date_col])

    df["month"] = df[date_col].dt.to_period("M").astype(str)
    df["category"] = df[category_col].astype(str)

    kpis = {
        "revenue": round(float(df[revenue_col].sum()), 2),
        "orders": int(df[order_col].nunique()),
        "customers": int(df[customer_col].nunique()),
    }

    monthly = (
        df.groupby("month", as_index=False)[revenue_col]
        .sum()
        .rename(columns={revenue_col: "revenue"})
        .sort_values("month")
    )

    category = (
        df.groupby("category", as_index=False)[revenue_col]
        .sum()
        .rename(columns={revenue_col: "revenue"})
        .sort_values("revenue", ascending=False)
    )

    records = (
        df[["month", "category", revenue_col, order_col, customer_col]]
        .rename(
            columns={
                revenue_col: "revenue",
                order_col: "order_id",
                customer_col: "customer_id",
            }
        )
        .to_dict("records")
    )

    filters = {
        "months": sorted(df["month"].dropna().unique().tolist()),
        "categories": sorted(df["category"].dropna().unique().tolist()),
    }

    insights: list[str] = []
    if not monthly.empty:
        top_month = monthly.loc[monthly["revenue"].idxmax()]
        insights.append(
            f"Highest monthly revenue was {top_month['revenue']:.2f} in {top_month['month']}."
        )

    if not category.empty:
        top_category = category.iloc[0]
        insights.append(
            f"Top category by revenue is {top_category['category']} with {top_category['revenue']:.2f}."
        )

    avg_order_value = kpis["revenue"] / max(kpis["orders"], 1)
    insights.append(f"Average order value is {avg_order_value:.2f}.")

    return AnalysisResult(
        kpis=kpis,
        monthly_series=monthly.to_dict("records"),
        category_series=category.to_dict("records"),
        records=records,
        filters=filters,
        insights=insights,
    )


@app.route("/", methods=["GET"])
def index():
    dataset_id = request.args.get("dataset")
    analysis = DATASETS.get(dataset_id) if dataset_id else None
    return render_template("index.html", analysis=analysis, dataset_id=dataset_id)


@app.route("/upload", methods=["POST"])
def upload():
    file = request.files.get("csv_file")
    if file is None or file.filename == "":
        return render_template("index.html", error="Please choose a CSV file."), 400

    try:
        stream = io.StringIO(file.stream.read().decode("utf-8"))
        df = pd.read_csv(stream)
        result = analyze_dataframe(df)
    except Exception as exc:  # broad catch to surface parsing/mapping issues cleanly
        return render_template("index.html", error=f"CSV processing failed: {exc}"), 400

    dataset_id = str(uuid.uuid4())
    DATASETS[dataset_id] = {
        "kpis": result.kpis,
        "monthly_series": result.monthly_series,
        "category_series": result.category_series,
        "records": result.records,
        "filters": result.filters,
        "insights": result.insights,
    }
    return redirect(url_for("index", dataset=dataset_id))


if __name__ == "__main__":
    app.run(debug=True)
