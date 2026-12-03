import json
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
api_spec = importlib.util.spec_from_file_location("axflow_api", ROOT / "backend" / "api.py")
api = importlib.util.module_from_spec(api_spec)
sys.modules[api_spec.name] = api
api_spec.loader.exec_module(api)


def setup_run(tmp_path, monkeypatch):
    run_id = "run-test"
    run_dir = tmp_path / run_id
    run_dir.mkdir()
    (run_dir / "summary.json").write_text(
        json.dumps({"shortfall_count": 0}), encoding="utf-8"
    )
    monkeypatch.setattr(api, "BASE_RUNS_DIR", str(tmp_path))
    monkeypatch.setattr(api, "RUNS", {})
    monkeypatch.setenv(
        "APPROVAL_ROLE_TOKENS",
        json.dumps({"purchase_lead": "purchase-secret", "finance_lead": "finance-secret"}),
    )
    api.app.config["TESTING"] = True
    return run_id, api.app.test_client()


def test_decision_requires_a_role_bound_token(tmp_path, monkeypatch):
    run_id, client = setup_run(tmp_path, monkeypatch)

    response = client.post(
        f"/api/runs/{run_id}/decision",
        json={"decision": "APPROVED", "role": "purchase_lead"},
    )
    assert response.status_code == 401

    response = client.post(
        f"/api/runs/{run_id}/decision",
        headers={"X-Auth-Token": "purchase-secret"},
        json={"decision": "APPROVED", "role": "finance_lead"},
    )
    assert response.status_code == 403


def test_decision_api_fails_closed_when_tokens_are_not_configured(monkeypatch):
    monkeypatch.delenv("APPROVAL_ROLE_TOKENS", raising=False)
    response = api.app.test_client().post(
        "/api/runs/run-test/decision",
        json={"decision": "APPROVED", "role": "purchase_lead"},
    )
    assert response.status_code == 503


def test_worker_uses_simulation_required_approvers(tmp_path, monkeypatch):
    run_id = "run-worker"
    out_dir = tmp_path / run_id
    out_dir.mkdir()
    (out_dir / "decision.json").write_text(
        json.dumps({"required_approvers": ["group_ceo"], "approvals": [], "audit": []}),
        encoding="utf-8",
    )
    (out_dir / "summary.json").write_text(
        json.dumps({"domain_constraint_check": {"status": "PASSED"}}),
        encoding="utf-8",
    )
    monkeypatch.setattr(api, "RUNS_DIR", str(tmp_path))
    monkeypatch.setattr(api, "RUNS", {run_id: {"id": run_id}})
    monkeypatch.setattr(api.subprocess, "call", lambda command: 0)
    monkeypatch.setattr(api, "generate_recommendations", lambda run_dir: {})

    api.run_worker(run_id, "/tmp/demand.csv", "base")

    assert api.RUNS[run_id]["approval_state"]["required_roles"] == ["group_ceo"]
    assert "group_ceo" in api.RUNS[run_id]["approval_state"]["approvals"]


def test_latest_role_decision_controls_run_status(tmp_path, monkeypatch):
    run_id, client = setup_run(tmp_path, monkeypatch)
    headers = {"X-Auth-Token": "purchase-secret"}

    for decision, expected_status in (
        ("APPROVED", "APPROVED"),
        ("REJECTED", "REJECTED"),
        ("APPROVED", "APPROVED"),
    ):
        response = client.post(
            f"/api/runs/{run_id}/decision",
            headers=headers,
            json={"decision": decision, "role": "purchase_lead"},
        )
        assert response.status_code == 200
        assert response.json["run_status"] == expected_status
