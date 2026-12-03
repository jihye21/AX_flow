import csv
import importlib.util
from pathlib import Path

import pytest


def test_false_covenant_values_are_not_counted_as_breaches(tmp_path):
    for dependency in ("pandas", "matplotlib", "reportlab"):
        pytest.importorskip(dependency)

    repo_root = Path(__file__).resolve().parents[1]
    report_path = repo_root / "masil-poc" / "backend" / "generate_report.py"
    spec = importlib.util.spec_from_file_location("masil_poc_generate_report", report_path)
    report = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(report)

    projection = tmp_path / "projection.csv"
    with projection.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh, delimiter="|")
        writer.writerow([
            "date",
            "opening_balance_krw",
            "ar_collections_krw",
            "ap_none_payments_krw",
            "po_outflows_krw",
            "closing_balance_krw",
            "covenant_breach",
        ])
        writer.writerow(["2026-07-01", "4000000000", "0", "0", "0", "4000000000", "False"])

    summary = report.summarize(report.read_proj(str(projection)))

    assert summary["breach_flag"] is False
    assert summary["breach_period"] is None
