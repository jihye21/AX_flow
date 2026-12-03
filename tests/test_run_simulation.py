import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import run_simulation


def test_requested_scenario_is_passed_to_simulator(tmp_path, monkeypatch):
    repo_root = Path(__file__).resolve().parents[1]
    demand = repo_root / "campaign_demand_base.csv"
    data_dir = repo_root / "data_file"
    out_dir = tmp_path / "run-conservative"
    captured_command = []

    class FakeProcess:
        stdout = ()

        def __init__(self, command, **kwargs):
            captured_command.extend(command)
            projection = Path(command[command.index("--out") + 1]) / "full_cash_projection.csv"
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

        def wait(self):
            return 0

    monkeypatch.setattr(run_simulation.subprocess, "Popen", FakeProcess)

    result = run_simulation.run_simulation_main(
        str(demand),
        "conservative",
        str(out_dir),
        data_dir_provided=str(data_dir),
    )

    scenario_index = captured_command.index("--scenario")
    assert captured_command[scenario_index + 1] == "conservative"
    assert result == 0
    metadata = json.loads((out_dir / "run_metadata.json").read_text(encoding="utf-8"))
    assert metadata["scenario"] == "conservative"
