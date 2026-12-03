# backend/action_handler.py
import os
import json
import uuid
from tools import mock_supplier
from integrations import supplier_adapter_template
from utils import idempotency

def execute_approval(run_out, approval_id, po_id, amount, actor, signature_token=None, execute_mode="dry"):
    """
    execute_mode: "dry" or "real"
    This function chooses mock or real adapter based on FEATURE_REAL_EXECUTION env.
    """
    run_id = None
    # try get run_id from run_metadata.json
    meta_path = os.path.join(run_out, "run_metadata.json")
    if os.path.exists(meta_path):
        try:
            run_id = json.load(open(meta_path)).get("run_id")
        except Exception:
            run_id = "unknown-run"
    else:
        run_id = "unknown-run"

    event_id = f"E-EXEC-{uuid.uuid4().hex[:8]}"
    # idempotency key
    idem_key = idempotency.make_key(run_id, po_id, approval_id)

    feature_real = os.getenv("FEATURE_REAL_EXECUTION", "false").lower() == "true"
    # honor execute_mode param: allow forcing dry in prod if needed
    real_exec = feature_real and execute_mode == "real"

    if real_exec:
        # call real adapter (template) - implement send_payment in supplier_adapter_template
        try:
            resp = supplier_adapter_template.send_payment(run_id=run_id, po_id=po_id, amount=amount, idempotency_key=idem_key)
            event = {
                "event_id": event_id,
                "run_id": run_id,
                "entity_type": "PO",
                "entity_id": po_id,
                "event_type": "SUPPLIER_SENT",
                "actor": actor,
                "payload": resp,
                "timestamp": mock_supplier.now_iso()
            }
            mock_supplier.write_event(run_out, event)
            return event
        except Exception as e:
            # log failure event
            event = {
                "event_id": event_id,
                "run_id": run_id,
                "entity_type": "PO",
                "entity_id": po_id,
                "event_type": "SUPPLIER_FAILED",
                "actor": actor,
                "payload": {"error": str(e)},
                "timestamp": mock_supplier.now_iso()
            }
            mock_supplier.write_event(run_out, event)
            raise
    else:
        # dry-run / mock supplier
        ev = mock_supplier.simulate_response(po_id=po_id, amount=amount, scenario="random", run_id=run_id, supplier="MockSup")
        mock_supplier.write_event(run_out, ev)
        return ev